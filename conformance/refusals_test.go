// SPDX-License-Identifier: MIT

package conformance_test

// Each demographic template refuses a party that holds what it keeps out.

import (
	"encoding/json"
	"math/rand/v2"
	"strings"
	"testing"
	"time"

	"github.com/cadasto/openehr-sdk-go/openehr/instance"
	"github.com/cadasto/openehr-sdk-go/openehr/serialize/canjson"
	"github.com/cadasto/openehr-sdk-go/openehr/templatecompile"
	"github.com/cadasto/openehr-sdk-go/openehr/validation"

	reference "github.com/cadasto/openehr-reference-content"
)

// Each template makes a promise about the parties it accepts: a patient that
// holds an identifier and an identity, a care team that holds no
// relationship, relationships whose targets are of the right class. Each case
// below breaks one promise in a party the SDK generated from the template,
// which the template accepts unchanged, and expects the validator to refuse
// it at the node that breaks it.

// generatedJSON is the instance the SDK generates from the template under
// policy, as a canonical JSON object to mutate.
func generatedJSON(t *testing.T, c *templatecompile.Compiled, policy instance.Policy) map[string]any {
	t.Helper()
	v, err := instance.Generate(t.Context(), c, instance.Options{
		Policy:    policy,
		Now:       time.Date(2026, 11, 19, 12, 0, 0, 0, time.UTC),
		UIDSource: instance.UIDsFrom(rand.NewPCG(1, 2)),
	})
	if err != nil {
		t.Fatalf("Generate(%s, %s): %v", c.TemplateID(), policy, err)
	}
	b, err := canjson.Marshal(v)
	if err != nil {
		t.Fatalf("canjson.Marshal(%s): %v", c.TemplateID(), err)
	}
	var m map[string]any
	if err := json.Unmarshal(b, &m); err != nil {
		t.Fatalf("json.Unmarshal(%s): %v", c.TemplateID(), err)
	}
	return m
}

func detailItems(t *testing.T, party map[string]any) []any {
	t.Helper()
	d, ok := party["details"].(map[string]any)
	if !ok {
		t.Fatalf("generated %v has no details", party["_type"])
	}
	items, _ := d["items"].([]any)
	return items
}

func detailElement(t *testing.T, party map[string]any, nodeID string) map[string]any {
	t.Helper()
	for _, it := range detailItems(t, party) {
		if e := it.(map[string]any); e["archetype_node_id"] == nodeID {
			return e
		}
	}
	t.Fatalf("generated %v has no details item %s", party["_type"], nodeID)
	return nil
}

// clusterOf is the details item of party whose archetype_node_id is
// archetypeID: an archetyped cluster the party's template placed there.
func clusterOf(t *testing.T, party map[string]any, archetypeID string) map[string]any {
	t.Helper()
	for _, it := range detailItems(t, party) {
		if c := it.(map[string]any); c["archetype_node_id"] == archetypeID {
			return c
		}
	}
	t.Fatalf("generated %v has no details item %s", party["_type"], archetypeID)
	return nil
}

// itemOf is the item of cluster whose archetype_node_id is nodeID.
func itemOf(t *testing.T, cluster map[string]any, nodeID string) map[string]any {
	t.Helper()
	items, _ := cluster["items"].([]any)
	for _, it := range items {
		if e := it.(map[string]any); e["archetype_node_id"] == nodeID {
			return e
		}
	}
	t.Fatalf("generated cluster %v has no item %s", cluster["archetype_node_id"], nodeID)
	return nil
}

func relationshipOf(t *testing.T, party map[string]any, archetypeID string) map[string]any {
	t.Helper()
	rels, _ := party["relationships"].([]any)
	for _, r := range rels {
		if rel := r.(map[string]any); rel["archetype_node_id"] == archetypeID {
			return rel
		}
	}
	t.Fatalf("generated %v has no relationship %s", party["_type"], archetypeID)
	return nil
}

func identityOf(t *testing.T, party map[string]any, nodeID string) map[string]any {
	t.Helper()
	ids, _ := party["identities"].([]any)
	for _, i := range ids {
		if id := i.(map[string]any); id["archetype_node_id"] == nodeID {
			return id
		}
	}
	t.Fatalf("generated %v has no identity %s", party["_type"], nodeID)
	return nil
}

func TestDemographicTemplatesRefuseWhatTheyKeepOut(t *testing.T) {
	t.Parallel()
	const (
		patient       = reference.PatientTemplateID
		provider      = reference.CareProviderTemplateID
		role          = reference.RoleTemplateID
		agent         = reference.AgentTemplateID
		careTeam      = reference.CareTeamTemplateID
		org           = reference.OrganisationTemplateID
		group         = reference.GroupTemplateID
		careRel       = "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.care_relationship.v1"
		assignRel     = "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.role_assignment.v1"
		memberRel     = "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.party_membership.v1"
		partOfRel     = "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.part_of.v1"
		locationID    = "openEHR-DEMOGRAPHIC-CLUSTER.location.v1"
		schedulingID  = "openEHR-DEMOGRAPHIC-CLUSTER.scheduling.v1"
		annotationsID = "openEHR-DEMOGRAPHIC-CLUSTER.annotations.v1"
	)
	compiled := map[string]*templatecompile.Compiled{}
	for _, id := range []string{patient, provider, role, agent, careTeam, org, group} {
		compiled[id] = mustTemplate(t, id)
	}
	// A fresh copy of each template's generated party, for one case to change.
	party := func(id string) map[string]any { return generatedJSON(t, compiled[id], instance.Large) }

	tests := []struct {
		name     string
		template string
		mutate   func(p map[string]any)
		wantPath string
		wantCode string
	}{
		{
			name: "patient with a qualification", template: patient,
			mutate: func(p map[string]any) {
				d := p["details"].(map[string]any)
				d["items"] = append(detailItems(t, p), detailElement(t, party(provider), "at0024"))
			},
			wantPath: "/details/items[at0024]", wantCode: "slot_fill",
		},
		{
			// Additional details admits only the clusters the template names:
			// any other cluster, such as one that could carry a photo, stays out.
			name: "patient with a cluster its template does not name", template: patient,
			mutate: func(p map[string]any) {
				d := p["details"].(map[string]any)
				d["items"] = append(detailItems(t, p), clusterOf(t, party(org), annotationsID))
			},
			wantPath: "/details/items", wantCode: "slot_fill",
		},
		{
			name: "patient with a membership", template: patient,
			mutate: func(p map[string]any) {
				p["relationships"] = append(p["relationships"].([]any), relationshipOf(t, party(provider), memberRel))
			},
			wantPath: "/relationships", wantCode: "slot_fill",
		},
		{
			name: "patient with two pseudonyms", template: patient,
			mutate: func(p map[string]any) {
				p["identities"] = append(p["identities"].([]any), identityOf(t, p, "at0043"))
			},
			wantPath: "/identities[at0043]", wantCode: "cardinality",
		},
		{
			name: "patient without an identity", template: patient,
			mutate:   func(p map[string]any) { p["identities"] = []any{} },
			wantPath: "/identities", wantCode: "cardinality",
		},
		{
			name: "patient without an identifier", template: patient,
			mutate: func(p map[string]any) {
				var keep []any
				for _, it := range detailItems(t, p) {
					if it.(map[string]any)["archetype_node_id"] != "at0002" {
						keep = append(keep, it)
					}
				}
				p["details"].(map[string]any)["items"] = keep
			},
			wantPath: "/details/items[at0002]", wantCode: "cardinality",
		},
		{
			name: "patient in the care of a role", template: patient,
			mutate: func(p map[string]any) {
				relationshipOf(t, p, careRel)["target"].(map[string]any)["type"] = "ROLE"
			},
			wantPath: "/target/type", wantCode: "primitive_not_in_list",
		},
		{
			// Nationality and religion are patient facts: the care provider keeps them out.
			name: "care provider with a nationality", template: provider,
			mutate: func(p map[string]any) {
				d := p["details"].(map[string]any)
				d["items"] = append(detailItems(t, p), detailElement(t, party(patient), "at0059"))
			},
			wantPath: "/details/items[at0059]", wantCode: "slot_fill",
		},
		{
			name: "care provider with a religion or belief", template: provider,
			mutate: func(p map[string]any) {
				d := p["details"].(map[string]any)
				d["items"] = append(detailItems(t, p), detailElement(t, party(patient), "at0060"))
			},
			wantPath: "/details/items[at0060]", wantCode: "slot_fill",
		},
		{
			name: "name assembly order outside its codes", template: patient,
			mutate: func(p map[string]any) {
				name := identityOf(t, p, "at0031")["details"].(map[string]any)
				code := itemOf(t, name, "at0067")["value"].(map[string]any)["defining_code"].(map[string]any)
				code["code_string"] = "at0005"
			},
			wantPath: "/items[at0067]/value/defining_code", wantCode: "primitive_not_in_list",
		},
		{
			name: "care provider with a care relationship", template: provider,
			mutate: func(p map[string]any) {
				p["relationships"] = append(p["relationships"].([]any), relationshipOf(t, party(patient), careRel))
			},
			wantPath: "/relationships", wantCode: "slot_fill",
		},
		{
			name: "role with a relationship", template: role,
			mutate:   func(p map[string]any) { p["relationships"] = party(patient)["relationships"] },
			wantPath: "/relationships", wantCode: "prohibited",
		},
		{
			name: "agent assigned a person as its role", template: agent,
			mutate: func(p map[string]any) {
				relationshipOf(t, p, assignRel)["target"].(map[string]any)["type"] = "PERSON"
			},
			wantPath: "/target/type", wantCode: "primitive_not_in_list",
		},
		{
			name: "care team with a member list", template: careTeam,
			mutate:   func(p map[string]any) { p["relationships"] = party(provider)["relationships"] },
			wantPath: "/relationships", wantCode: "prohibited",
		},
		{
			name: "care team status outside its codes", template: careTeam,
			mutate: func(p map[string]any) {
				code := detailElement(t, p, "at0003")["value"].(map[string]any)["defining_code"].(map[string]any)
				code["code_string"] = "at0010"
			},
			wantPath: "/details/items[at0003]/value/defining_code", wantCode: "primitive_not_in_list",
		},
		{
			// A location nests one level: a bed holds no location.
			name: "bed holding a location", template: org,
			mutate: func(p map[string]any) {
				room := clusterOf(t, p, locationID)
				bed := itemOf(t, room, locationID)
				bed["items"] = append(bed["items"].([]any), itemOf(t, clusterOf(t, party(org), locationID), locationID))
			},
			wantPath: "/items[" + locationID + "]", wantCode: "slot_fill",
		},
		{
			name: "organisation with two scheduling clusters", template: org,
			mutate: func(p map[string]any) {
				d := p["details"].(map[string]any)
				d["items"] = append(detailItems(t, p), clusterOf(t, party(org), schedulingID))
			},
			wantPath: "/details/items[" + schedulingID + "]", wantCode: "cardinality",
		},
		{
			name: "location status outside its codes", template: org,
			mutate: func(p map[string]any) {
				code := itemOf(t, clusterOf(t, p, locationID), "at0003")["value"].(map[string]any)["defining_code"].(map[string]any)
				code["code_string"] = "at0011"
			},
			wantPath: "/items[at0003]/value/defining_code", wantCode: "primitive_not_in_list",
		},
		{
			name: "organisation part of a person", template: org,
			mutate: func(p map[string]any) {
				relationshipOf(t, p, partOfRel)["target"].(map[string]any)["type"] = "PERSON"
			},
			wantPath: "/target/type", wantCode: "primitive_not_in_list",
		},
		{
			name: "organisation with a care relationship", template: org,
			mutate: func(p map[string]any) {
				p["relationships"] = append(p["relationships"].([]any), relationshipOf(t, party(patient), careRel))
			},
			wantPath: "/relationships", wantCode: "slot_fill",
		},
		{
			name: "group with a member list", template: group,
			mutate:   func(p map[string]any) { p["relationships"] = party(provider)["relationships"] },
			wantPath: "/relationships", wantCode: "prohibited",
		},
		{
			name: "group with two annotations clusters", template: group,
			mutate: func(p map[string]any) {
				d := p["details"].(map[string]any)
				d["items"] = append(detailItems(t, p), clusterOf(t, party(group), annotationsID))
			},
			wantPath: "/details/items[" + annotationsID + "]", wantCode: "cardinality",
		},
		{
			name: "group characteristic without a value", template: group,
			mutate: func(p map[string]any) {
				c := detailElement(t, p, "at0012")
				var keep []any
				for _, it := range c["items"].([]any) {
					if it.(map[string]any)["archetype_node_id"] != "at0014" {
						keep = append(keep, it)
					}
				}
				c["items"] = keep
			},
			wantPath: "/items[at0014]", wantCode: "cardinality",
		},
	}

	for id, c := range compiled {
		t.Run("generated "+id+" is accepted", func(t *testing.T) {
			b, err := json.Marshal(party(id))
			if err != nil {
				t.Fatal(err)
			}
			if res := validation.ValidateJSON(b, newRoot(t, roots[id].rmType), c); !res.OK {
				t.Errorf("ValidateJSON(generated %s) refused it: %v", id, res.Issues)
			}
		})
	}
	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			p := party(tc.template)
			tc.mutate(p)
			b, err := json.Marshal(p)
			if err != nil {
				t.Fatal(err)
			}
			res := validation.ValidateJSON(b, newRoot(t, roots[tc.template].rmType), compiled[tc.template])
			for _, is := range res.Issues {
				if strings.Contains(is.Path, tc.wantPath) && is.Code == tc.wantCode {
					return
				}
			}
			t.Errorf("ValidateJSON(%s, %s): want a %s issue at %s, got OK=%v issues %v",
				tc.template, tc.name, tc.wantCode, tc.wantPath, res.OK, res.Issues)
		})
	}
}
