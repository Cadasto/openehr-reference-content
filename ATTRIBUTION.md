# Attribution

The archetypes and templates in this repository are authored by Cadasto and licensed under [CC-BY-SA 4.0](LICENSE); the Go and Python code under [MIT](LICENSE-MIT).
They build on the work below. Each local archetype says in its `references` what it took from each source. Only Code24, whose archetypes were used in writing them, is named in their `other_contributors`.

## openEHR CKM clusters (vendored and embedded)

**Source:** the openEHR Clinical Knowledge Manager, <https://ckm.openehr.org/ckm/>, exported as ADL and XML from `https://ckm.openehr.org/ckm/rest/v1/archetypes/{cid}/{adl|xml}` on 2026-11-19.

| Archetype | CKM id | Revision |
|---|---|---|
| `openEHR-EHR-CLUSTER.structured_name.v1` | 1013.1.5359 | 1.0.3 |
| `openEHR-EHR-CLUSTER.address.v1` | 1013.1.273 | 1.1.3 |
| `openEHR-EHR-CLUSTER.electronic_communication.v1` | 1013.1.5356 | 1.0.4 |
| `openEHR-EHR-CLUSTER.person.v1` | 1013.1.5358 | 1.0.5 |
| `openEHR-EHR-CLUSTER.device.v1` | 1013.1.17 | 1.1.6 |

**Licence:** © openEHR Foundation, licensed under the Creative Commons Attribution-ShareAlike 4.0 International License.

**Vendored:** [`models/remote/org.openehr/`](models/remote/org.openehr/), unmodified CKM exports; the sha256 of each file is pinned in its `MANIFEST.txt`.
**Embedded:** the demographic templates under [`tech/templates/`](tech/templates/) embed these clusters where their slots are filled, so they are under the same terms.

## openEHR CKM demographic drafts (structure)

The local archetypes follow the structure of the CKM demographic drafts `openEHR-DEMOGRAPHIC-PERSON.person.v0`, `PERSON.person-patient.v0`, `PARTY_IDENTITY.person_name.v0`, `ROLE.individual_provider.v0`, `CAPABILITY.individual_credentials.v0`, `ORGANISATION.organisation.v0` and `PARTY_IDENTITY.organisation_name.v0`, © openEHR Foundation, licensed under Creative Commons Attribution-ShareAlike 3.0. The openEHR Foundation did not take part in writing the local archetypes, so they acknowledge the drafts in their references and do not name it as a contributor.
The organisation's kinds of name (`openEHR-DEMOGRAPHIC-ORGANISATION.organisation.v1`, at0021 to at0028) are adapted from `organisation_name.v0`, which takes them from ISO/DTS 27527:2007 Provider Identification.
CC-BY-SA 3.0 lets an adaptation be licensed under a later version of the licence, as these archetypes are.

## Code24 demographic archetypes (contribution)

The local archetypes were written using, and are inspired by, the demographic archetypes Code24 (the Netherlands) uses in its care software: `PERSON.person.v2`, `PARTY_IDENTITY.person_name.v2`, `ADDRESS.address.v2`, `ORGANISATION.organisation.v2`, `GROUP.Group.v2`, `GROUP.Structure.v1`, `GROUP.Resource.v1`, `ROLE.Role.v1`, `AGENT.Agent.v1`, `CLUSTER.person_identifier_insurance.v2`, `CLUSTER.person_identifier_wid.v2`, `CLUSTER.room.v1`, `CLUSTER.annotations.v1` and `ADDRESS.residence_principle.v2`, and by the relationships of its demographic model.
Where a concept is the same, `CLUSTER.health_insurance.v1`, `CLUSTER.identity_document.v1` and `CLUSTER.location.v1` keep Code24's at-codes, so data can move over by code; `CLUSTER.annotations.v1` adapts Code24's annotations cluster. The terms and descriptions are written here. Each local archetype names Code24 as another contributor.

## Nictiz zibs (alignment)

The person, organisation and health insurance archetypes are aligned with the Dutch health and care information models (zibs) Patient, NameInformation, AddressInformation, ContactInformation, ContactPerson, MaritalStatus, Nationality, LifeStance, HealthcareProvider and Payer, published by Nictiz, <https://zibs.nl>.
Where a concept is the same, they use the zibs' published content, and the Dutch terms follow the zibs' Dutch names. Nictiz did not take part in writing them, so they acknowledge the zibs in their references and do not name Nictiz as a contributor.

## HL7 FHIR R4, HL7 v2 and HL7 v3 code systems

The coded lists mirror value sets of HL7 FHIR R4 (4.0.1), <https://hl7.org/fhir/R4/>: AdministrativeGender, NameUse, AddressUse, ContactPointUse, marital-status (HL7 v3 MaritalStatus), DeviceNameType, FHIRDeviceStatus, CareTeamStatus, care-team-category, organization-type, GroupType, LocationType (location-physical-type) and LocationStatus, and the HL7 code system name-assembly-order, <https://terminology.hl7.org/>.
Their codes are bound in the archetypes' `term_bindings`, as are the HL7 v2 table 0203 identifier types of a passport (PPN) and a driving licence (DL); [`docs/design/demographic-model.md`](docs/design/demographic-model.md) lists each terminology id with its canonical URL.
Elements name the FHIR R4 extensions they correspond to, such as patient-nationality, patient-religion, the HumanName extensions and the ADXP extensions on Address.line, and copy no content from them.
FHIR® is a registered trademark of Health Level Seven International.

## ISO 3166-1

A person's nationality names ISO 3166-1 alpha-2 country codes, under openEHR's terminology id `ISO_3166-1`, as the code system to prefer; the archetypes hold no country codes.

## LOINC

The categories of `openEHR-DEMOGRAPHIC-GROUP.care_team.v1` are bound to LOINC answer codes (LA27975-4, LA27976-2, LA27977-0, LA27978-8, LA28865-6, LA28866-4, LA27980-4, LA28867-2), whose display names they use.
This material contains content from LOINC (<http://loinc.org>). LOINC is copyright © Regenstrief Institute, Inc. and the Logical Observation Identifiers Names and Codes (LOINC) Committee and is available at no cost under the license at <http://loinc.org/license>. LOINC® is a registered United States trademark of Regenstrief Institute, Inc.

## openehr-sdk-go

The EHR_STATUS and FOLDER templates, first published as `generic_ehr_status.v1` and `generic_folder.v1` and now `openEHR-EHR-EHR_STATUS.t_ehr_status.v1` and `openEHR-EHR-FOLDER.t_folder.v1`, and the generator under [`tools/generator/`](tools/generator/), were first published in [openehr-sdk-go](https://github.com/Cadasto/openehr-sdk-go) under the MIT License, © Sebastian Iancu.
The templates are relicensed here under CC-BY-SA 4.0 by their authors, with their uids and constraints unchanged; the generator stays MIT.
