// SPDX-License-Identifier: MIT

package conformance_test

// A PERSON's languages are optional: a service may not know which languages
// a patient or a care provider speaks, and a client should not have to guess
// one. Each PERSON template accepts a party with no languages at all.

import (
	"bytes"
	"encoding/json"
	"testing"

	reference "github.com/cadasto/openehr-reference-content"
	"github.com/cadasto/openehr-sdk-go/openehr/instance"
	"github.com/cadasto/openehr-sdk-go/openehr/templatecompile"
	"github.com/cadasto/openehr-sdk-go/openehr/validation"
)

// withoutLanguages is the party the SDK generates from c under the Large
// policy, which holds languages, with its languages left out, as canonical
// JSON.
func withoutLanguages(t *testing.T, c *templatecompile.Compiled) []byte {
	t.Helper()
	p := generatedJSON(t, c, instance.Large)
	if _, ok := p["languages"]; !ok {
		t.Fatalf("generated %s holds no languages to leave out", c.TemplateID())
	}
	delete(p, "languages")
	b, err := json.Marshal(p)
	if err != nil {
		t.Fatal(err)
	}
	return b
}

func TestPersonTemplatesAcceptNoLanguages(t *testing.T) {
	t.Parallel()
	for _, id := range []string{
		reference.PatientTemplateID, reference.CareProviderTemplateID,
		reference.PatientV2TemplateID, reference.CareProviderV2TemplateID,
	} {
		t.Run(id, func(t *testing.T) {
			t.Parallel()
			c := mustTemplate(t, id)
			if res := validation.ValidateJSON(withoutLanguages(t, c), newRoot(t, roots[id].rmType), c); !res.OK {
				t.Errorf("ValidateJSON(%s with no languages): OK = false, want true; issues: %+v", id, res.Issues)
			}
		})
	}
}

// TestNoLanguagesRefusedWhereALanguageIsMandatory is the control: with the
// occurrences of its languages' DV_TEXT made to start at 1, as the care
// provider template had them up to v0.3.0, the template refuses the party
// with no languages at /languages, so TestPersonTemplatesAcceptNoLanguages
// fails for a template that asks for a language.
func TestNoLanguagesRefusedWhereALanguageIsMandatory(t *testing.T) {
	t.Parallel()
	const id = reference.CareProviderTemplateID
	doc := document(t, id)
	attr := bytes.Index(doc, []byte("<rm_attribute_name>languages</rm_attribute_name>"))
	if attr < 0 {
		t.Fatalf("%s constrains no languages attribute", id)
	}
	start := attr + bytes.Index(doc[attr:], []byte("<occurrences>"))
	end := attr + bytes.Index(doc[attr:], []byte("</occurrences>"))
	occurrences := doc[start:end]
	if bytes.Count(occurrences, []byte("<lower>0</lower>")) != 1 {
		t.Fatalf("%s: the occurrences of the languages' DV_TEXT do not start at 0: %s", id, occurrences)
	}
	changed := bytes.Join([][]byte{
		doc[:start],
		bytes.Replace(occurrences, []byte("<lower>0</lower>"), []byte("<lower>1</lower>"), 1),
		doc[end:],
	}, nil)
	opt, err := readStrict(changed)
	if err != nil {
		t.Fatal(err)
	}
	c, err := compileStrict(opt)
	if err != nil {
		t.Fatal(err)
	}
	res := validation.ValidateJSON(withoutLanguages(t, c), newRoot(t, roots[id].rmType), c)
	for _, is := range res.Issues {
		if is.Code == "cardinality" && is.Path == "/languages" {
			return
		}
	}
	t.Errorf("ValidateJSON(%s with no languages) against the template that asks for a language: want a cardinality issue at /languages, got OK=%v issues %v",
		id, res.OK, res.Issues)
}
