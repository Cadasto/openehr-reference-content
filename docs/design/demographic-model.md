# The demographic model

How the demographic archetypes and templates are shaped, and why.
The normative definitions are the openEHR Reference Model's demographic package, <https://specifications.openehr.org/releases/RM/latest/demographic.html>.

## One archetype per class, one template per use

`PERSON.person` carries no role: identifiers, names with their national parts, a pseudonym, birth and death, administrative gender, nationality, religion or belief, qualifications, contacts, contact persons, additional details, languages and relationships.
The two PERSON templates select from it what one use needs:

| Template | Use | Holds | Keeps out |
|---|---|---|---|
| `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1` | A patient, the subject of an EHR | Identifiers (at least one, such as the patient number), names, a pseudonym, date of birth, gender, death, marital status, multiple birth, place of birth, nationality, religion or belief, addresses, telecom, languages, contact persons, health insurance, identity documents; care relationships and role assignments | Qualifications, any other cluster in the additional details, memberships, acting on behalf, a second pseudonym |
| `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1` | A member of staff who provides care | Names, identifiers, date of birth, gender, qualifications, contacts, languages; memberships and role assignments | Death and birth details, nationality, religion or belief, contact persons, additional details, pseudonyms, care relationships |
| `openEHR-DEMOGRAPHIC-PERSON.t_patient.v2` | As v1, smaller | Identifiers (at least one), names (at least one), date of birth, gender, death, marital status, multiple birth, place of birth (city or town, and country), nationality, addresses, telecom, languages, health insurance, identity documents; care relationships and role assignments | As v1, and a pseudonym, religion or belief, contact persons, an address's geolocation and use, the street and house number parts of a postal address |
| `openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v2` | As v1, smaller | Names, identifiers, gender, qualifications, contacts, languages; memberships and role assignments | As v1, and the date of birth, an address's geolocation and use, the street and house number parts of a postal address |

ROLE, AGENT, ORGANISATION and the two GROUPs each have an archetype and a template of their own.

One human being who is both a patient and a care provider is two parties, one from each template.
The Reference Model reads a person as one actor who plays many roles. Here a service may store a patient's party with its identifying values masked, and a ROLE is a function that many actors share, so the patient side and the care-provider side are kept as two parties.

Qualification (`at0024`) is care-provider content in the role-neutral PERSON archetype; `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1` keeps it out.
Moving it to an archetype of its own would remove a node, which needs a `.v2` of the archetype.

## A patient is one party, whose identifying values can be masked

`openEHR-DEMOGRAPHIC-PERSON.t_patient.v1` is the one party that stands for a patient: the subject an EHR_STATUS references, and who the patient is.
A service that keeps identifying values apart from the record may store the party with them masked: each masked ELEMENT keeps its node, loses its value and carries the null flavour masked (openehr code 272).
So every ELEMENT of the template leaves its value optional and puts no constraint on its null flavour.
A masked name is still a PARTY_IDENTITY, so the party keeps the identity the Reference Model requires; the identifier stays mandatory, and the pseudonym is optional.

## Clusters in a party's details

Each party archetype ends its details with an "Additional details" slot.
A template fills it with the clusters its use needs, and with no other, so a cluster the template does not name is refused there.
Five local clusters fill these slots:

| Cluster | Placed in | Holds | FHIR R4 |
|---|---|---|---|
| `health_insurance.v1` | `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1` | A cover for the cost of care: coverage identifier, insured member number, type, plan, period of cover, the payer's identifier and name, when it was last verified | Coverage |
| `identity_document.v1` | `openEHR-DEMOGRAPHIC-PERSON.t_patient.v1` | A document that establishes identity: its number, type, validity, a check against a register of lost and stolen documents, and who verified the identity and when | Patient.identifier |
| `location.v1` | `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1` | A place where care takes place: code, name, physical type, status, blocked periods, default characteristics, the places within it | Location |
| `scheduling.v1` | `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1`, each of its locations, `openEHR-DEMOGRAPHIC-AGENT.t_agent.v1` | Whether and how the resource can be planned: plannable, capacity, the location a device stands in | Schedule |
| `annotations.v1` | `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1`, `openEHR-DEMOGRAPHIC-AGENT.t_agent.v1`, `openEHR-DEMOGRAPHIC-GROUP.t_group.v1` | Short annotations, each named by a key the deployment chooses | an extension |

- The payer of a cover may be an insurer or another payer, such as a public body that pays for a person's care by where the person lives.
- A location nests one level: the organisation's locations hold the places within them, such as a room its beds, and a bed holds no location. A site, a building or a wing with an identity of its own is an ORGANISATION, linked to its parent by `part_of`.
- A patient holds no annotations: a keyed text would escape the masking that a service applies to the patient's identifying elements.
- No cluster holds an image: a party holds no photo of a person and no scan of a document.

## Names, identifiers and contacts

- Names are PARTY_IDENTITYs. The identity's name is its purpose, the kind of name: FHIR NameUse for a person, DeviceNameType for an agent, the kinds of the CKM `organisation_name` draft for an organisation.
- Identifiers go in details, as DV_IDENTIFIER: the kind of identifier in `type` (for example a code of HL7 v2 table 0203: MR, PI, ANON, NI, PPN, XX), the scheme's authority in `issuer`, the organisation that assigned it in `assigner`. National numbers need no element of their own.
- A person's name details also hold the national parts of a name: initials, call name, own prefix and family name, partner prefix and family name, and the order in which the family names are combined (HL7 name-assembly-order NL1 to NL4). Each corresponds to a FHIR R4 HumanName extension.
- A CONTACT is named by its purpose, FHIR AddressUse and ContactPointUse; its `time_validity` is the period of use. Postal addresses and electronic addresses are ADDRESSes holding the CKM `address` and `electronic_communication` clusters. A postal address also holds its street name, house number, house number letter and house number addition beside the cluster, each corresponding to a FHIR ADXP extension on Address.line. An organisation's contacts leave out `home`, which FHIR does not allow for one.
- From version 2 of `openEHR-DEMOGRAPHIC-PERSON.t_patient`, `openEHR-DEMOGRAPHIC-PERSON.t_care_provider` and `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation`, a postal address holds its address cluster only: the street name, house number, house number letter and house number addition beside it are left out, and the street is written in the cluster's address line. An address holds no geolocation: the address cluster's geolocation code (`at0021`), latitude (`at0007`), longitude (`at0008`), altitude (`at0009`) and map URL (`at0019`) are left out of the template, so an instance that holds one is refused, and so is its use (`at0014`): a contact's addresses take the use the contact is named by. The patient's version 2 holds no pseudonym (`at0043`), so a person name is the identity it asks for, and no religion or belief (`at0060`); the care provider's version 2 holds no date of birth (`at0003`). The patient's place of birth holds its city or town (`at0002`) and its country (`at0006`) and nothing else, the patient's version 2 holds no contact persons (`at0029`): no next of kin, family member or emergency contact, and the organisation's version 2 holds none either (`at0018`), nor any scheduling cluster, for itself or for its rooms and beds. Version 1 of each still accepts them.

## Relationships

A PARTY_RELATIONSHIP is held by its source party and versioned with it, as the Reference Model has it.
The source is always the smaller party:

| Relationship | Source | Target | Meaning |
|---|---|---|---|
| `care_relationship` | A patient | PERSON, GROUP or ORGANISATION | The patient is in the target's care, as primary or responsible care provider, care team, case manager or managing organisation |
| `party_membership` | A member | GROUP or ORGANISATION | The source is a member of the target, in a role and a specialty; one membership may be marked preferred, the one whose role is shown by default |
| `role_assignment` | An actor | ROLE | The source holds the role |
| `acting_on_behalf` | An actor | ORGANISATION, PERSON or GROUP | The source acts for the target, on a stated basis |
| `part_of` | An organisation | ORGANISATION | The source is a part of the target, such as a ward of a hospital |

- The archetype id is the relationship's type, so a query or a rule selects relationships by archetype, and each archetype constrains the class of its target.
- A group is only ever a target. A care team's members and patients hold their relationships to it, so admitting a patient or adding a member writes the patient or the member, never the group. Neither GROUP template holds a relationship; FHIR's CareTeam.managingOrganization and Group.managingEntity have no place in them.
- The reverse side is read, not stored: a provider's patients, or a team's members, are the relationships that target it.

## ROLE

`ROLE.performer` is mandatory in the Reference Model, and the archetype keeps it so.
A role may then be held by one actor, named in its performer, or a service may keep one ROLE per function and record who holds it through `role_assignment` relationships, which departs from the model's own reading of `performer`.
Capabilities name what the role permits, such as access scopes, and what it requires.

## Coded lists and FHIR

Every coded list is local codes that match an HL7 FHIR R4 value set one to one, with the FHIR code in each code's description, and each element's comment names the FHIR element it corresponds to.
Text is allowed beside the codes where FHIR's binding is extensible.

Each list that mirrors an HL7 code system is also bound to it in the archetype's `term_bindings`, under that code system's own id, the last segment of its canonical URL.
The generator lists these ids in `TERMINOLOGY` in `tools/generator/content.py`, and refuses a binding to any other id, or to a code that the bound term's description does not name.

| Terminology id | Canonical URL | Bound lists |
|---|---|---|
| `administrative-gender` | <http://hl7.org/fhir/administrative-gender> | Person: administrative gender |
| `v3-MaritalStatus` | <http://terminology.hl7.org/CodeSystem/v3-MaritalStatus> | Person: marital status |
| `name-use` | <http://hl7.org/fhir/name-use> | Person: kind of name |
| `name-assembly-order` | <http://terminology.hl7.org/CodeSystem/name-assembly-order> | Person: name assembly order |
| `address-use` | <http://hl7.org/fhir/address-use> | Person and organisation: purpose of a contact |
| `device-status` | <http://hl7.org/fhir/device-status> | Agent: status |
| `device-nametype` | <http://hl7.org/fhir/device-nametype> | Agent: kind of name |
| `organization-type` | <http://terminology.hl7.org/CodeSystem/organization-type> | Organisation: type |
| `care-team-status` | <http://hl7.org/fhir/care-team-status> | Care team: status |
| `group-type` | <http://hl7.org/fhir/group-type> | Group: member type |
| `location-physical-type` | <http://terminology.hl7.org/CodeSystem/location-physical-type> | Location: physical type |
| `location-status` | <http://hl7.org/fhir/location-status> | Location: status |
| `v2-0203` | <http://terminology.hl7.org/CodeSystem/v2-0203> | Identity document: passport (PPN) and driving licence (DL) |
| `LOINC` | <http://loinc.org> | Care team: categories |

A person's nationality is text, and coding it with ISO 3166-1 alpha-2, under openEHR's terminology id `ISO_3166-1`, is preferred.
An ADL 1.4 constraint to that terminology, `[ISO_3166-1::]`, is valid ADL but archie's parser refuses the hyphen in it, so the archetype leaves the element open to any text; a coded `ISO_3166-1` value validates as text.

## Left out

- Clinical observations about a person, such as sex, gender identity, ethnicity or occupation: they belong in the health record.
- Photos of a person and scans of a document: a party holds data, not images.
- Care settings, such as the ward a patient stays on today, and whether a place is occupied: they follow from admissions, which the health record holds.
- Occupancy and over-capacity limits of a location: they belong to the service that plans stays.
- The geolocation of an address (geolocation code, latitude, longitude, altitude, map URL), and any part of a place of birth besides its city or town and its country, in version 2 of the templates that hold addresses.
- Contact persons of a patient, family members included, in `openEHR-DEMOGRAPHIC-PERSON.t_patient.v2`, and of an organisation in `openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v2`, which holds no scheduling either. No template links a person to a relative as a party of its own.
