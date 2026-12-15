# Changelog

All notable changes to this repository are recorded here, in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Every change to a template's document is listed under the release that ships it.
A template id never starts refusing an instance it accepted before: a change that would ships under a new id.

## [Unreleased]

## [0.5.0] - 2026-12-15

### Changed

- **Templates:** the patient, care provider and organisation templates are smaller and simpler, as `openEHR-DEMOGRAPHIC-PERSON.t_patient.v2.0.0`, `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v2.0.0` and `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v2.0.0`. Each refuses an instance its v1 accepted, so each is a new major. The Go constants `PatientTemplateID`, `CareProviderTemplateID` and `OrganisationTemplateID` keep their names and now name v2.0.0. The nodes a v2 leaves out are absent from its OPT, so an instance that holds one is refused.
  - All three: every address leaves out its geolocation (geolocation code, latitude, longitude, altitude, map URL) and its use, which the contact holding it already names; a postal address holds its address cluster only, with no street name, house number, house number letter or house number addition beside it, and writes the street in the address line.
  - Patient: no pseudonym, so a person name is the identity it asks for; no religion or belief; no contact persons (next of kin, family members, emergency contacts); a place of birth with its city or town and its country only.
  - Care provider: no date of birth.
  - Organisation: no contact persons, and no scheduling for itself, its rooms or their beds.
- **Templates:** `openEHR-DEMOGRAPHIC-GROUP.t_group.v1.0.1` names `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v2` in its misuse, where v1.0.0 named the organisation's v1, no longer shipped; it accepts and refuses the same instances, so `GroupTemplateID` moves to v1.0.1.
- **Policy:** the repository ships the latest version of each template, a new major included; an earlier version stays in the release that shipped it.

### Removed

- **Templates:** `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0`, `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0` and `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0`, and their examples, replaced by their v2.0.0. A server that stored a v1 keeps it, and the instances written against it, until it removes it; an instance of v1 that holds a node v2 leaves out is refused by v2.

### Added

- **Conformance:** a check that each v2 refuses the example instance its v1 shipped with in v0.4.0, kept under `conformance/testdata/v1/`, at exactly the nodes it leaves out, and that each v2 generates none of the clusters it no longer embeds.
- **Tooling:** the generator's `drop` refuses to remove the last child of an attribute, which would leave the attribute admitting anything; such an attribute is closed with existence `0..0` instead.

## [0.4.0] - 2026-12-14

### Changed

- **Templates:** every template id is now a structured id with a `t_` concept and the template's full version, the structured form openEHR's artefact identification recommends, without a namespace, so a later change ships under a new version that a server keeps beside the earlier ones: `generic_ehr_status.v1` is now `openEHR-EHR-EHR_STATUS.t_ehr_status.v1.0.0`, `generic_folder.v1` `openEHR-EHR-FOLDER.t_folder.v1.0.0`, `PERSON-Patient.v1` `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0`, `PERSON-CareProvider.v1` `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0`, `ROLE-generic-role.v1` `openEHR-DEMOGRAPHIC-ROLE.t_role.v1.0.0`, `AGENT-generic-agent.v1` `openEHR-DEMOGRAPHIC-AGENT.t_agent.v1.0.0`, `GROUP-CareTeam.v1` `openEHR-DEMOGRAPHIC-GROUP.t_care_team.v1.0.0`, `ORGANISATION-generic.v1` `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0` and `GROUP-generic.v1` `openEHR-DEMOGRAPHIC-GROUP.t_group.v1.0.0`. The old ids are no longer shipped: an instance names the new id, and a server that stored an old template keeps it until it removes it. The Go constants keep their names.
- **Archetypes:** the party archetypes drop generic from their ids: `PERSON.person.v1`, `ORGANISATION.organisation.v1`, `GROUP.group.v1`, `ROLE.role.v1` and `AGENT.agent.v1`. `EHR_STATUS.generic.v1` and `FOLDER.generic.v1` keep theirs, the archetype id other CDRs give a default EHR_STATUS.
- **Archetypes:** Cadasto is the original author and the copyright holder of the local archetypes and templates. Each archetype names Code24, whose demographic archetypes were used in writing it, as another contributor, and its references acknowledge the openEHR CKM drafts and the Dutch zibs it is aligned with.

### Added

- **Archetypes:** every local archetype is in Dutch as well as English: its description, terms and comments, following the Dutch names of the zibs where a concept is the same. The templates stay English.
- **Tooling:** the generator writes each archetype's translations from `tools/generator/translations/{language}.json` and refuses one that misses or adds a term.
- **Archetypes:** `CLUSTER.health_insurance.v1`, a person's cover for the cost of care by an insurer or another payer (FHIR Coverage), and `CLUSTER.identity_document.v1`, a document that establishes a person's identity and its checks, with no image of it.
- **Archetypes:** `CLUSTER.location.v1`, a place where care takes place, such as a room or a bed, with the places within it (FHIR Location), and `CLUSTER.scheduling.v1`, whether and how a location, a device or a unit can be planned (FHIR Schedule).
- **Archetypes:** `CLUSTER.annotations.v1`, short annotations about a party, each under a key a deployment chooses, as the element's name.
- **Archetypes:** `PERSON.person` gains Nationality and Religion or belief in its details, and the national parts of a name (initials, call name, own and partner prefix and family name, and their assembly order, bound to HL7 name-assembly-order), all optional.
- **Archetypes:** `PERSON.person` and `ORGANISATION.organisation` hold a postal address's street name, house number, house number letter and house number addition beside its address cluster, all optional.
- **Archetypes:** `PARTY_RELATIONSHIP.party_membership` gains Specialty and Preferred, the membership whose role is shown and used by default, both optional.
- **Archetypes:** the coded lists of the person, agent, organisation, care team and group archetypes are bound to the HL7 code systems they mirror (administrative gender, marital status, name use, address use, device status and name type, organisation type, care team status, group type).
- **Templates:** `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0` holds health insurance and identity documents in its additional details, and no other cluster there; it still accepts every instance it accepted.
- **Templates:** `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0` holds its locations, each with the locations within it and a bed holding none, and scheduling for itself and each location; `openEHR-DEMOGRAPHIC-AGENT.t_agent.v1.0.0` holds its scheduling; both still accept every instance they accepted.
- **Templates:** `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0`, `openEHR-DEMOGRAPHIC-AGENT.t_agent.v1.0.0` and `openEHR-DEMOGRAPHIC-GROUP.t_group.v1.0.0` hold one annotations cluster each; the patient holds none; all three still accept every instance they accepted.
- **Templates:** `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0` holds nationality, religion or belief and the national name parts; `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0` holds the name parts and leaves nationality and religion out; both still accept every instance they accepted.
- **Templates:** `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0`, `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0` and `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0` hold the street name and house number parts of a postal address; all three still accept every instance they accepted.
- **Templates:** `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0`, `openEHR-DEMOGRAPHIC-AGENT.t_agent.v1.0.0` and `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0` take a membership's specialty and preferred flag; all three still accept every instance they accepted.
- **Tooling:** the generator lists the code systems a term binding may use, each with its canonical URL, and refuses a binding to any other, or one whose code the bound term's description does not name.
- **Templates:** every template that embeds a newly bound archetype carries its bindings; none accepts or refuses anything it did not before.
- **Docs:** the demographic model describes the five clusters and where each goes, the national name and address parts, the bindings with each terminology id's canonical URL, why one human being who is both patient and care provider is two parties, and what is still left out.
- **Conformance:** a check that each template's generated instance holds the nodes it gained, and a check that the patient refuses a cluster its template does not name.

## [0.3.1] - 2026-12-09

### Fixed

- **Templates:** `PERSON-CareProvider.v1` accepts a care provider with no languages, or with several, as `PERSON-Patient.v1` does: it held its languages to exactly one DV_TEXT, the archetype's old default, which a validator that reads a mandatory member as a request for the list refused when the party held none. It still accepts every instance it accepted, so a consumer that stored a copy should replace it.
- **Conformance:** a check that each PERSON template accepts a party with no languages, with a control that a template asking for a language refuses it.

## [0.3.0] - 2026-11-25

### Changed

- **Templates:** `PERSON-Patient.v1` is now the one party that stands for a patient: it takes in everything `PERSON-PatientIdentity.v1` held (names with their structured parts, a full date of birth, date and time of death, marital status, multiple birth, place of birth, addresses, telecom, contact persons, and languages, now any number of them), keeps its mandatory identifier, care relationships and role assignments, and makes its pseudonym optional; it still accepts every instance it accepted, so a consumer that stored a copy should replace it.
- **Templates:** every element of `PERSON-Patient.v1` leaves its value optional and puts no constraint on its null flavour, so a service can store the patient with its identifying values masked (null flavour `272|masked|`), which the `conformance` module now checks.
- **Archetypes:** `PERSON.generic_person` lets `languages` hold any number of DV_TEXTs, where it held exactly one, and its use names a patient and a care provider as the templates built on it; `PERSON-CareProvider.v1` keeps exactly one language, so its document is unchanged.
- **Tooling:** the generator writes the occurrences of a node without a node id when they are not `1..1`.

### Removed

- **Templates:** `PERSON-PatientIdentity.v1`, its example and the Go constant `PatientIdentityTemplateID`, since a patient's identity is held in `PERSON-Patient.v1`; a server that stored the template keeps it, and a Go program that names the constant no longer compiles.

## [0.2.0] - 2026-11-22

### Added

- **Examples:** an example instance of each template in canonical JSON, `tech/templates/{template-id}/instances/{template-id}.json`, generated with openehr-sdk-go by `make examples` and checked against its template by `make ci`.

### Changed

- **Templates:** `generic_ehr_status.v1` and `generic_folder.v1` accept more: their other details and details may now be an ITEM_TREE defined by an archetype as well as a plain one, and they still accept every instance they accepted, so a consumer that stored a copy should replace it ([#1](https://github.com/Cadasto/openehr-reference-content/issues/1)).
- **Archetypes:** `EHR_STATUS.generic` and `FOLDER.generic` keep `ITEM_TREE[at0001]`, now `0..1`, and add the slot `ITEM_TREE[at0002]` for an `openEHR-EHR-ITEM_TREE` archetype.
- **Tooling:** a template can keep a slot open (`keep_open`), which the generator writes into the OPT as an `ARCHETYPE_SLOT`; the `conformance` module checks with openehr-sdk-go v0.52.0.

## [0.1.0] - 2026-11-20

### Added

- **Templates:** `generic_ehr_status.v1` and `generic_folder.v1`, the generic EHR_STATUS and FOLDER templates, with the template ids, uids and constraints they had in openehr-sdk-go, now generated from archetypes of their own.
- **Templates:** `PERSON-Patient.v1`, `PERSON-PatientIdentity.v1`, `PERSON-CareProvider.v1`, `ROLE-generic-role.v1`, `AGENT-generic-agent.v1`, `GROUP-CareTeam.v1`, `ORGANISATION-generic.v1` and `GROUP-generic.v1`, one for each party a demographic service holds.
- **Archetypes:** thirteen local ADL 1.4 archetypes: `EHR_STATUS.generic`, `FOLDER.generic`, `PERSON.generic_person`, `ROLE.generic_role`, `AGENT.generic_agent`, `GROUP.care_team`, `GROUP.generic_group`, `ORGANISATION.generic_organisation`, and the relationships `care_relationship`, `party_membership`, `role_assignment`, `acting_on_behalf` and `part_of`.
- **CKM clusters:** `structured_name.v1`, `address.v1`, `electronic_communication.v1`, `person.v1` and `device.v1`, vendored under `models/remote/org.openehr/` and pinned by sha256.
- **Go module:** package `reference` embeds the templates (`TemplateIDs`, `OPT`) with no dependency outside the standard library.
- **Tooling:** the generator under `tools/generator/`, `make generate`, `make check`, `make sync`, `make ci`, and the `conformance` module that checks every template with openehr-sdk-go.

[Unreleased]: https://github.com/Cadasto/openehr-reference-content/compare/v0.5.0...HEAD
[0.5.0]: https://github.com/Cadasto/openehr-reference-content/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Cadasto/openehr-reference-content/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/Cadasto/openehr-reference-content/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/Cadasto/openehr-reference-content/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Cadasto/openehr-reference-content/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Cadasto/openehr-reference-content/releases/tag/v0.1.0
