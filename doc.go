// SPDX-License-Identifier: MIT

// Package reference ships a reference set of openEHR operational templates
// (OPT 1.4, English) for the classes besides COMPOSITION whose instances name
// a template: EHR_STATUS and FOLDER, and one template for each
// party a demographic service holds.
//
//   - openEHR-EHR-EHR_STATUS.t_ehr_status.v1 ([EHRStatusTemplateID]) and openEHR-EHR-FOLDER.t_folder.v1
//     ([FolderTemplateID]): the archetype id a CDR gives an EHR_STATUS or a
//     FOLDER by default, with their details left open.
//   - openEHR-DEMOGRAPHIC-PERSON.t_patient.v1 ([PatientTemplateID]): the one party that stands for
//     a patient: identifiers, at least one, names and an optional pseudonym,
//     birth, gender, death, marital status, addresses, telecom, languages,
//     contact persons, care relationships and role assignments. Every element
//     leaves its value optional and accepts the null flavour masked, so a
//     service can store the party with its identifying values masked.
//     Version 2 ([PatientV2TemplateID]) holds no pseudonym, no religion or
//     belief and no contact persons, keeps geolocation and use out of its
//     addresses, and holds a city or town and a country as the place of
//     birth.
//   - openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1 ([CareProviderTemplateID]): a care provider,
//     with memberships of care teams and organisations and role assignments.
//     Version 2 ([CareProviderV2TemplateID]) holds no date of birth and
//     keeps geolocation and use out of its addresses.
//   - openEHR-DEMOGRAPHIC-ROLE.t_role.v1 ([RoleTemplateID]): a function actors perform,
//     with its capabilities; no relationships.
//   - openEHR-DEMOGRAPHIC-AGENT.t_agent.v1 ([AgentTemplateID]): a software application, a
//     device or a service, with the parties it acts for.
//   - openEHR-DEMOGRAPHIC-GROUP.t_care_team.v1 ([CareTeamTemplateID]): a care team; no
//     relationships.
//   - openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1 ([OrganisationTemplateID]): an organisation,
//     with the organisation it is part of, memberships and role assignments.
//     Version 2 ([OrganisationV2TemplateID]) holds no contact persons and
//     no scheduling, and keeps geolocation and use out of its addresses.
//   - openEHR-DEMOGRAPHIC-GROUP.t_group.v1 ([GroupTemplateID]): any other group, such as a
//     household or a cohort; no relationships.
//
// [OPT] returns a template's XML document and [TemplateIDs] lists the ids.
// The package depends on nothing outside the standard library: a program
// compiles a document with the openEHR SDK of its choice, for example
// github.com/cadasto/openehr-sdk-go's aom14.ReadOperationalTemplate and
// templatecompile.Compile.
//
// The archetypes the templates are built from, and the generator that writes
// both, are in the module's repository, not in the package.
//
// # Licence
//
// The templates are licensed under the Creative Commons
// Attribution-ShareAlike 4.0 International License: they embed published
// openEHR CKM archetypes, © openEHR Foundation, under the same terms. The Go
// and Python code is MIT. The repository's LICENSE, LICENSE-MIT and
// ATTRIBUTION.md files say which applies where.
//
// # Stability
//
// A server stores these templates, and the instances written against them,
// so the document under a template id never changes. Every change to a
// template ships under a new version of its id, which carries the
// template's full version: patch when no instance changes its answer, minor
// when the template accepts more, major when it refuses an instance it
// accepted. A constant's value moves to each new minor or patch version; a
// new major ships beside the previous one, whose template and constant stay.
// A server keeps the versions it stored beside the new one. The CHANGELOG
// records any change to a document, under the release that ships it.
package reference
