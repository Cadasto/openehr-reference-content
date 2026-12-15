// SPDX-License-Identifier: MIT

package conformance_test

// Version 2 of the patient, care provider and organisation templates keeps
// geolocation and use out of every address, and the street and house number parts
// out of every postal address, which keeps its street in the address line;
// the patient's and the organisation's v2 also hold no contact persons, the
// organisation's v2 no scheduling, the patient's v2 no pseudonym and no
// religion or belief, the care provider's v2 no date of birth, and the
// patient's v2 holds a place of birth with a city or town and a country only.

import (
	"encoding/json"
	"strings"
	"testing"

	"github.com/cadasto/openehr-sdk-go/openehr/instance"
	"github.com/cadasto/openehr-sdk-go/openehr/validation"

	reference "github.com/cadasto/openehr-reference-content"
)

const (
	addressCluster = "openEHR-EHR-CLUSTER.address.v1"
	personCluster  = "openEHR-EHR-CLUSTER.person.v1"
)

// geolocation are the elements of the CKM address cluster that locate an
// address on a map: geolocation code, latitude, longitude, altitude and map
// URL.
var geolocation = []string{"at0021", "at0007", "at0008", "at0009", "at0019"}

// addressUse is the address cluster's Use, which every v2 leaves out.
const addressUse = "at0014"

// birthplaceOut are the elements of the address cluster the place of birth
// keeps out besides geolocation and use: all but city or town (at0002) and
// country (at0006).
var birthplaceOut = []string{"at0001", "at0003", "at0004", "at0005", "at0010", "at0018"}

// refusal is an issue a v2 must raise at least once.
type refusal struct {
	name  string
	match func(validation.Issue) bool
}

// absentAt is the issue raised for a node code directly under the attribute
// at attr that the template no longer lists: no child of the attribute
// matches it. The validator names a node that occurs more than once by its
// position, so the code is read from the issue's detail.
func absentAt(attr, code string) refusal {
	return refusal{attr + "[" + code + "]", func(is validation.Issue) bool {
		rest, ok := strings.CutPrefix(is.Path, attr+"[")
		return ok && is.Code == "slot_fill" && !strings.Contains(rest, "/") &&
			strings.Contains(is.Detail, "["+code+"]")
	}}
}

// absentIn is the issue raised for the element code of any address, which
// the template no longer lists.
// The validator names an address in a contact person by its position, so
// only the element's own step is matched.
func absentIn(code string) refusal {
	suffix := "/items[" + code + "]"
	return refusal{"any address" + suffix, func(is validation.Issue) bool {
		return is.Code == "slot_fill" && strings.HasSuffix(is.Path, suffix)
	}}
}

// unfilled is the issue raised for a cluster of the archetype archetypeID in
// a place whose slot the template no longer fills. The validator names the
// place by its position, and the cluster's archetype in the issue's detail.
func unfilled(name, archetypeID string) refusal {
	return refusal{name, func(is validation.Issue) bool {
		return is.Code == "slot_fill" && strings.Contains(is.Detail, "["+archetypeID+"]")
	}}
}

var (
	contactPerson = unfilled("contact person", personCluster)
	scheduling    = unfilled("scheduling", schedulingCluster)
)

// streetParts are the issues raised for the street name, house number,
// house number letter and house number addition beside the address cluster
// of a postal address, whose codes are codes, where the template no longer
// lists them.
func streetParts(codes ...string) []refusal {
	var r []refusal
	for _, code := range codes {
		suffix := "/details/items[" + code + "]"
		r = append(r, refusal{"postal address" + suffix, func(is validation.Issue) bool {
			return is.Code == "slot_fill" && strings.HasPrefix(is.Path, "/contacts[") && strings.HasSuffix(is.Path, suffix)
		}})
	}
	return r
}

// TestV2RefusesWhatItsV1Accepted validates the party the SDK generates from
// each v1 template under the Large policy, which v1 accepts and which holds
// every element v1 allows, against the template's v2. The v2 must refuse it
// at each node it leaves out, and nowhere else.
func TestV2RefusesWhatItsV1Accepted(t *testing.T) {
	t.Parallel()
	var geo []refusal
	for _, code := range append(append([]string{}, geolocation...), addressUse) {
		geo = append(geo, absentIn(code))
	}
	// The place of birth is matched by its whole path, so a contact address
	// does not count for it; an issue counts for the first refusal it
	// matches, so the place of birth goes first.
	birthplace := "/details/items[" + addressCluster + "]"
	var patient []refusal
	for _, code := range append(append(append([]string{}, geolocation...), addressUse), birthplaceOut...) {
		patient = append(patient, absentAt(birthplace+"/items", code))
	}
	patient = append(patient, absentAt("/identities", "at0043"), absentAt("/details/items", "at0060"))
	patient = append(append(patient, geo...), contactPerson)
	personStreet := streetParts("at0072", "at0073", "at0074", "at0075")
	patient = append(patient, personStreet...)

	tests := []struct {
		v1, v2 string
		want   []refusal
	}{
		{v1: reference.PatientTemplateID, v2: reference.PatientV2TemplateID, want: patient},
		{
			v1: reference.CareProviderTemplateID, v2: reference.CareProviderV2TemplateID,
			want: append(append(append([]refusal{}, geo...), personStreet...), absentAt("/details/items", "at0003")),
		},
		{
			v1: reference.OrganisationTemplateID, v2: reference.OrganisationV2TemplateID,
			want: append(append(append([]refusal{}, geo...), contactPerson, scheduling),
				streetParts("at0043", "at0044", "at0045", "at0046")...),
		},
	}
	for _, tc := range tests {
		t.Run(tc.v2, func(t *testing.T) {
			t.Parallel()
			v1 := mustTemplate(t, tc.v1)
			p := generatedJSON(t, v1, instance.Large)
			for _, code := range geolocation {
				if !holds(p["contacts"], addressCluster, code) {
					t.Fatalf("generated Large %s holds no contact address with %s, so it shows nothing", tc.v1, code)
				}
			}
			b, err := json.Marshal(p)
			if err != nil {
				t.Fatal(err)
			}
			if res := validation.ValidateJSON(b, newRoot(t, roots[tc.v1].rmType), v1); !res.OK {
				t.Fatalf("ValidateJSON(generated %s) against itself refused it: %v", tc.v1, res.Issues)
			}

			res := validation.ValidateJSON(b, newRoot(t, roots[tc.v2].rmType), mustTemplate(t, tc.v2))
			seen := make([]bool, len(tc.want))
			for _, is := range res.Issues {
				i := -1
				for j, w := range tc.want {
					if w.match(is) {
						i = j
						break
					}
				}
				if i < 0 {
					t.Errorf("%s refused %s at %s (%s), which it does not leave out", tc.v2, tc.v1, is.Path, is.Code)
					continue
				}
				seen[i] = true
			}
			for i, w := range tc.want {
				if !seen[i] {
					t.Errorf("%s did not refuse %s", tc.v2, w.name)
				}
			}
		})
	}
}

// TestV2HoldsNoneOfWhatItDropped checks each v2 the other way round: the
// party the SDK generates from it holds no cluster of an archetype it no
// longer embeds, where its v1's does.
func TestV2HoldsNoneOfWhatItDropped(t *testing.T) {
	t.Parallel()
	tests := []struct{ v1, v2, archetypeID string }{
		{reference.PatientTemplateID, reference.PatientV2TemplateID, personCluster},
		{reference.OrganisationTemplateID, reference.OrganisationV2TemplateID, personCluster},
		{reference.OrganisationTemplateID, reference.OrganisationV2TemplateID, schedulingCluster},
	}
	for _, tc := range tests {
		t.Run(tc.v2+" "+tc.archetypeID, func(t *testing.T) {
			t.Parallel()
			if !holds(generatedJSON(t, mustTemplate(t, tc.v1), instance.Large), tc.archetypeID) {
				t.Fatalf("generated Large %s holds no %s, so the check shows nothing", tc.v1, tc.archetypeID)
			}
			if holds(generatedJSON(t, mustTemplate(t, tc.v2), instance.Large), tc.archetypeID) {
				t.Errorf("generated Large %s holds a %s, want none", tc.v2, tc.archetypeID)
			}
		})
	}
}

// TestPatientV2NeedsAPersonName checks that the patient's v2, which holds no
// pseudonym, still asks for an identity, so a person name is the identity a
// patient must hold: without one the party is refused at /identities.
func TestPatientV2NeedsAPersonName(t *testing.T) {
	t.Parallel()
	c := mustTemplate(t, reference.PatientV2TemplateID)
	p := generatedJSON(t, c, instance.Large)
	p["identities"] = []any{}
	b, err := json.Marshal(p)
	if err != nil {
		t.Fatal(err)
	}
	res := validation.ValidateJSON(b, newRoot(t, "PERSON"), c)
	for _, is := range res.Issues {
		if is.Code == "cardinality" && is.Path == "/identities" {
			return
		}
	}
	t.Errorf("ValidateJSON(%s without an identity): want a cardinality issue at /identities, got OK=%v issues %v",
		reference.PatientV2TemplateID, res.OK, res.Issues)
}
