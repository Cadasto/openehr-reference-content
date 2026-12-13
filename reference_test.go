// SPDX-License-Identifier: MIT

package reference_test

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/xml"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"testing"

	reference "github.com/cadasto/openehr-reference-content"
)

// shipped pins each template the module ships: its constant and the SHA-256
// digest of its document. A change to a document fails
// TestDocumentDigestIsPinned until the same change moves the pin.
var shipped = []struct {
	constant string
	sha256   string
}{
	{reference.AgentTemplateID, "bf1beb23430d966f9c418d34d7b90b32abb5e1a22a337607bc314291e5bb3736"},
	{reference.CareTeamTemplateID, "74f62b5ac38b7cf445ef1b59abee36e7e39ae7c5eeabb525e6a51c9440d7ab76"},
	{reference.GroupTemplateID, "a62d5ad986664aabc19a946c7fd097aa282c7f8a321413e445ff779a21467061"},
	{reference.OrganisationTemplateID, "0c7d679aa6ea312822bb77f632a499b21c96d90977bc8ec0a6477f36f50cf006"},
	{reference.CareProviderTemplateID, "d8ffac7c60c0a36bacf98053a00a26262a754abf529c512283aae7eedbabea1c"},
	{reference.PatientTemplateID, "899e3034c04f793234f5bd604d642b922321463bb6bbc00708e35e933f40c597"},
	{reference.RoleTemplateID, "91fd311799e742c4d85331d3d6757d2fa1040b82b9e43b90af22886ead5f3ea8"},
	{reference.EHRStatusTemplateID, "3246cabe93565efe40f4845d1f33f4510c2284c913cb6a0c16a157062799f330"},
	{reference.FolderTemplateID, "7e66c5a1dc789ee30a109b7839e0c47cdc7d5513591cd182e03411ed8a0ce6f6"},
}

// TestTemplateIDsListEveryFolder holds TemplateIDs to the constants and to
// the folders under tech/templates, so a folder added without its constant,
// or a constant without its folder, fails here.
func TestTemplateIDsListEveryFolder(t *testing.T) {
	t.Parallel()
	var want []string
	for _, s := range shipped {
		want = append(want, s.constant)
	}
	slices.Sort(want)

	got := reference.TemplateIDs()
	if !slices.Equal(got, want) {
		t.Errorf("TemplateIDs() = %q, want the constants %q", got, want)
	}

	entries, err := os.ReadDir(filepath.Join("tech", "templates"))
	if err != nil {
		t.Fatal(err)
	}
	var folders []string
	for _, e := range entries {
		if e.Name() == "README.md" {
			continue
		}
		if !e.IsDir() {
			t.Errorf("tech/templates holds the file %s, want only its README.md and one folder per template", e.Name())
			continue
		}
		folders = append(folders, e.Name())
		opts, err := filepath.Glob(filepath.Join("tech", "templates", e.Name(), "opt", "*.opt"))
		if err != nil {
			t.Fatal(err)
		}
		if want := []string{filepath.Join("tech", "templates", e.Name(), "opt", e.Name()+".opt")}; !slices.Equal(opts, want) {
			t.Errorf("tech/templates/%s/opt holds %q, want %q", e.Name(), opts, want)
		}
	}
	if !slices.Equal(folders, want) {
		t.Errorf("tech/templates holds the folders %q, want one for each of %q", folders, want)
	}

	got[0] = "changed"
	if again := reference.TemplateIDs(); again[0] != want[0] {
		t.Errorf("changing one TemplateIDs result changed the next to %q: the calls share their slice", again)
	}
}

func TestOPTIsTheFileInANewSlice(t *testing.T) {
	t.Parallel()
	for _, s := range shipped {
		t.Run(s.constant, func(t *testing.T) {
			t.Parallel()
			want, err := os.ReadFile(filepath.Join("tech", "templates", s.constant, "opt", s.constant+".opt"))
			if err != nil {
				t.Fatal(err)
			}
			first, ok := reference.OPT(s.constant)
			if !ok || !bytes.Equal(first, want) {
				t.Fatalf("OPT(%q) = %d bytes, %t, want the %d bytes of its file, true", s.constant, len(first), ok, len(want))
			}
			clear(first)
			if next, _ := reference.OPT(s.constant); !bytes.Equal(next, want) {
				t.Errorf("clearing one OPT(%q) result changed the next: the calls share their bytes", s.constant)
			}
		})
	}
}

func TestOPTRefusesAnIDItDoesNotShip(t *testing.T) {
	t.Parallel()
	for _, id := range []string{"", "patient.v1.opt", "Patient.v1", "patient.v2", "../patient.v1", "*"} {
		if b, ok := reference.OPT(id); ok || b != nil {
			t.Errorf("OPT(%q) = %d bytes, %t, want nil, false", id, len(b), ok)
		}
	}
}

// TestDocumentNamesItsFolder holds each document's template id to the
// folder, the file and the constant that name it.
func TestDocumentNamesItsFolder(t *testing.T) {
	t.Parallel()
	for _, s := range shipped {
		doc, _ := reference.OPT(s.constant)
		var header struct {
			TemplateID string `xml:"template_id>value"`
		}
		if err := xml.Unmarshal(doc, &header); err != nil {
			t.Errorf("OPT(%q): %v", s.constant, err)
			continue
		}
		if header.TemplateID != s.constant {
			t.Errorf("OPT(%q) holds the template id %q, want %q", s.constant, header.TemplateID, s.constant)
		}
	}
}

func TestDocumentDigestIsPinned(t *testing.T) {
	t.Parallel()
	for _, s := range shipped {
		doc, _ := reference.OPT(s.constant)
		sum := sha256.Sum256(doc)
		if got := hex.EncodeToString(sum[:]); got != s.sha256 {
			t.Errorf("%s changed: its SHA-256 is %s, the pin is %s.\n"+
				"A server stores the template, with the instances written against it, so:\n"+
				"  - a change must not refuse an instance the template under the same id accepted before;\n"+
				"    a change that would ships under a new id (the next version), and the old id's template stays;\n"+
				"  - CHANGELOG.md records the change, under the release that ships it.\n"+
				"When the change keeps both rules, move this pin to %s in the same change.",
				s.constant, got, s.sha256, got)
		}
	}
}

// The templates the module ships, by template id.
func ExampleTemplateIDs() {
	for _, id := range reference.TemplateIDs() {
		fmt.Println(id)
	}
	// Output:
	// agent.v1
	// care_provider.v1
	// care_team.v1
	// ehr_status.v1
	// folder.v1
	// group.v1
	// organisation.v1
	// patient.v1
	// role.v1
}

// A template's document, for upload to a server.
func ExampleOPT() {
	doc, ok := reference.OPT(reference.PatientTemplateID)
	fmt.Println(ok, bytes.HasPrefix(doc, []byte("<?xml")))
	// Output:
	// true true
}
