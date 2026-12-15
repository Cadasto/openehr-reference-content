// SPDX-License-Identifier: MIT

package reference

import (
	"embed"
	"io/fs"
	"path"
	"slices"
)

// The template ids of the operational templates the module ships. Each id
// carries its template's full version, so a constant's value moves with each
// new minor or patch version of its template, and its name stays. A new major
// version ships beside the previous one under a constant of its own, whose
// name carries the major, such as PatientV2TemplateID.
const (
	// EHRStatusTemplateID is the template id of the EHR_STATUS template.
	EHRStatusTemplateID = "openEHR-EHR-EHR_STATUS.t_ehr_status.v1.0.0"
	// FolderTemplateID is the template id of the FOLDER template.
	FolderTemplateID = "openEHR-EHR-FOLDER.t_folder.v1.0.0"
	// PatientTemplateID is the template id of the patient template: the one
	// PERSON that stands for a patient.
	PatientTemplateID = "openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0"
	// PatientV2TemplateID is the template id of version 2 of the patient
	// template: it holds no pseudonym, no religion or belief and no contact
	// persons, its addresses hold no geolocation and no use, and its place of
	// birth holds a city or town and a country only.
	PatientV2TemplateID = "openEHR-DEMOGRAPHIC-PERSON.t_patient.v2.0.0"
	// CareProviderTemplateID is the template id of the care provider
	// template, a PERSON.
	CareProviderTemplateID = "openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0"
	// CareProviderV2TemplateID is the template id of version 2 of the care
	// provider template: it holds no date of birth, and its addresses hold no
	// geolocation and no use.
	CareProviderV2TemplateID = "openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v2.0.0"
	// RoleTemplateID is the template id of the role template.
	RoleTemplateID = "openEHR-DEMOGRAPHIC-ROLE.t_role.v1.0.0"
	// AgentTemplateID is the template id of the agent template: a software
	// application, a device or a service.
	AgentTemplateID = "openEHR-DEMOGRAPHIC-AGENT.t_agent.v1.0.0"
	// CareTeamTemplateID is the template id of the care team template, a
	// GROUP.
	CareTeamTemplateID = "openEHR-DEMOGRAPHIC-GROUP.t_care_team.v1.0.0"
	// OrganisationTemplateID is the template id of the organisation
	// template.
	OrganisationTemplateID = "openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0"
	// OrganisationV2TemplateID is the template id of version 2 of the
	// organisation template: it holds no contact persons and no scheduling,
	// and its addresses hold no geolocation and no use.
	OrganisationV2TemplateID = "openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v2.0.0"
	// GroupTemplateID is the template id of the template of a group other
	// than a care team.
	GroupTemplateID = "openEHR-DEMOGRAPHIC-GROUP.t_group.v1.0.0"
)

// templates holds tech/templates/{template-id}/opt/{template-id}.opt for
// each template.
//
//go:embed tech/templates/*/opt/*.opt
var templates embed.FS

// templateIDs are the ids of the templates in the embedded tree, sorted.
var templateIDs = func() []string {
	dirs, err := fs.ReadDir(templates, "tech/templates")
	if err != nil {
		panic("reference: list the embedded templates: " + err.Error())
	}
	ids := make([]string, 0, len(dirs))
	for _, d := range dirs {
		ids = append(ids, d.Name())
	}
	slices.Sort(ids)
	return ids
}()

// TemplateIDs returns the template ids of the operational templates the
// module ships, sorted, in a new slice on each call.
func TemplateIDs() []string {
	return slices.Clone(templateIDs)
}

// OPT returns the XML document of the operational template whose template id
// is templateID, byte for byte as the module embeds it, for upload to a
// server or for compiling. Each call returns a new slice, so a caller may
// change it without changing any other result. OPT reports false for an id
// the module does not ship, a major-version reference such as
// openEHR-DEMOGRAPHIC-PERSON.t_patient.v1 included: templateID is a full id.
func OPT(templateID string) ([]byte, bool) {
	if _, found := slices.BinarySearch(templateIDs, templateID); !found {
		return nil, false
	}
	// embed.FS copies the file's bytes on each read.
	b, err := templates.ReadFile(path.Join("tech/templates", templateID, "opt", templateID+".opt"))
	if err != nil {
		return nil, false
	}
	return b, true
}
