// SPDX-License-Identifier: MIT

package conformance_test

import (
	"strings"
	"testing"

	"github.com/cadasto/openehr-sdk-go/openehr/instance"

	reference "github.com/cadasto/openehr-reference-content"
)

const (
	insuranceCluster   = "openEHR-DEMOGRAPHIC-CLUSTER.health_insurance.v1"
	documentCluster    = "openEHR-DEMOGRAPHIC-CLUSTER.identity_document.v1"
	locationCluster    = "openEHR-DEMOGRAPHIC-CLUSTER.location.v1"
	schedulingCluster  = "openEHR-DEMOGRAPHIC-CLUSTER.scheduling.v1"
	annotationsCluster = "openEHR-DEMOGRAPHIC-CLUSTER.annotations.v1"
	membership         = "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.party_membership.v1"
)

// holds reports whether v holds, at any depth, a node whose
// archetype_node_id is ids[0], below it one whose id is ids[1], and so on.
func holds(v any, ids ...string) bool {
	if len(ids) == 0 {
		return true
	}
	switch n := v.(type) {
	case map[string]any:
		if n["archetype_node_id"] == ids[0] {
			for k, child := range n {
				if k != "archetype_node_id" && holds(child, ids[1:]...) {
					return true
				}
			}
			if len(ids) == 1 {
				return true
			}
		}
		for _, child := range n {
			if holds(child, ids...) {
				return true
			}
		}
	case []any:
		for _, child := range n {
			if holds(child, ids...) {
				return true
			}
		}
	}
	return false
}

// TestGeneratedPartiesHoldTheNewNodes checks that each template admits the
// nodes it gained: the SDK's Large instance of the template holds each one,
// at the place the template puts it.
func TestGeneratedPartiesHoldTheNewNodes(t *testing.T) {
	t.Parallel()
	tests := []struct {
		template string
		path     []string
	}{
		{template: reference.PatientTemplateID, path: []string{insuranceCluster}},
		{template: reference.PatientTemplateID, path: []string{documentCluster}},
		{template: reference.OrganisationTemplateID, path: []string{locationCluster, locationCluster}},
		{template: reference.OrganisationTemplateID, path: []string{locationCluster, locationCluster, schedulingCluster}},
		{template: reference.OrganisationTemplateID, path: []string{schedulingCluster}},
		{template: reference.AgentTemplateID, path: []string{schedulingCluster}},
		{template: reference.OrganisationTemplateID, path: []string{annotationsCluster}},
		{template: reference.AgentTemplateID, path: []string{annotationsCluster}},
		{template: reference.GroupTemplateID, path: []string{annotationsCluster}},
		{template: reference.CareProviderTemplateID, path: []string{membership, "at0004"}},
		{template: reference.CareProviderTemplateID, path: []string{membership, "at0005"}},
		{template: reference.PatientTemplateID, path: []string{"at0052", "at0072"}},
		{template: reference.PatientTemplateID, path: []string{"at0052", "at0073"}},
		{template: reference.PatientTemplateID, path: []string{"at0052", "at0074"}},
		{template: reference.PatientTemplateID, path: []string{"at0052", "at0075"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0052", "at0072"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0052", "at0073"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0052", "at0074"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0052", "at0075"}},
		{template: reference.OrganisationTemplateID, path: []string{"at0036", "at0043"}},
		{template: reference.OrganisationTemplateID, path: []string{"at0036", "at0044"}},
		{template: reference.OrganisationTemplateID, path: []string{"at0036", "at0045"}},
		{template: reference.OrganisationTemplateID, path: []string{"at0036", "at0046"}},
		{template: reference.PatientTemplateID, path: []string{"at0059"}},
		{template: reference.PatientTemplateID, path: []string{"at0060"}},
		{template: reference.PatientTemplateID, path: []string{"at0031", "at0061"}},
		{template: reference.PatientTemplateID, path: []string{"at0031", "at0062"}},
		{template: reference.PatientTemplateID, path: []string{"at0031", "at0063"}},
		{template: reference.PatientTemplateID, path: []string{"at0031", "at0064"}},
		{template: reference.PatientTemplateID, path: []string{"at0031", "at0065"}},
		{template: reference.PatientTemplateID, path: []string{"at0031", "at0066"}},
		{template: reference.PatientTemplateID, path: []string{"at0031", "at0067"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0031", "at0061"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0031", "at0062"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0031", "at0063"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0031", "at0064"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0031", "at0065"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0031", "at0066"}},
		{template: reference.CareProviderTemplateID, path: []string{"at0031", "at0067"}},
	}
	for _, tc := range tests {
		name := tc.template + " " + strings.Join(tc.path, " > ")
		t.Run(name, func(t *testing.T) {
			t.Parallel()
			p := generatedJSON(t, mustTemplate(t, tc.template), instance.Large)
			if !holds(p, tc.path...) {
				t.Errorf("generated Large %s holds no %s, want it", tc.template, strings.Join(tc.path, " > "))
			}
		})
	}
}
