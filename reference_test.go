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
	{reference.AgentTemplateID, "1a168bcd0648ba9ae16e6a5a3de2a182b670ebbad80fdf7f915859b2ed3f04ba"},
	{reference.CareTeamTemplateID, "0f275a197affeb8e32662ab9e959598dad929bb0b9201867a2cf362981c87f48"},
	{reference.GroupTemplateID, "5118040c88df7cc548f75d029729cb2c9f7ec9aff4441d4e362871b767a7a69c"},
	{reference.OrganisationTemplateID, "1acca45d98510f12a15c2f1a08985e83d80a310f8ef2ee3f0ad7f7c0afbdb9f1"},
	{reference.CareProviderTemplateID, "a9f2014a731bb8329994d190d9a013b5955d3319267efe5758cfc39462994af5"},
	{reference.PatientTemplateID, "42080be82d2fe659ed2fdeca169a9e4fb5667099d5126f0f3949a1fd28fc3e66"},
	{reference.RoleTemplateID, "3ed1b83e377bd83577f07a8ab864da218ed9a1fa8a894769de32750aadfac962"},
	{reference.EHRStatusTemplateID, "2522ff167713eee41776cfe6066cab7a48494e2664541329018696c759fed219"},
	{reference.FolderTemplateID, "8f049c0c84cf8fa127c4609fc1d8a669ad4eb0ee47a3aad14f32daaba23a58b4"},
	{reference.OrganisationV2TemplateID, "19be34918d3c9144ff5de949dd63d2b30df588b2c2ea48cab35ddb8661e0540e"},
	{reference.CareProviderV2TemplateID, "cd252c3b6ed79f99fa83ff972d7cf94e504aaac73fb5db7997c31e5986fc57f8"},
	{reference.PatientV2TemplateID, "9f01f236570e20c868125286c05c804937ab04d7d1b62f33a69a12a7c731d964"},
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
	for _, id := range []string{
		"", "*",
		"openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0.opt",
		"openEHR-DEMOGRAPHIC-PERSON.T_PATIENT.v1.0.0",
		"openEHR-DEMOGRAPHIC-PERSON.t_patient.v3.0.0",
		"openEHR-DEMOGRAPHIC-PERSON.t_patient.v1",
		"../openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0",
	} {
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
	// openEHR-DEMOGRAPHIC-AGENT.t_agent.v1.0.0
	// openEHR-DEMOGRAPHIC-GROUP.t_care_team.v1.0.0
	// openEHR-DEMOGRAPHIC-GROUP.t_group.v1.0.0
	// openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0
	// openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v2.0.0
	// openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0
	// openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v2.0.0
	// openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0
	// openEHR-DEMOGRAPHIC-PERSON.t_patient.v2.0.0
	// openEHR-DEMOGRAPHIC-ROLE.t_role.v1.0.0
	// openEHR-EHR-EHR_STATUS.t_ehr_status.v1.0.0
	// openEHR-EHR-FOLDER.t_folder.v1.0.0
}

// A template's document, for upload to a server.
func ExampleOPT() {
	doc, ok := reference.OPT(reference.PatientTemplateID)
	fmt.Println(ok, bytes.HasPrefix(doc, []byte("<?xml")))
	// Output:
	// true true
}
