# SPDX-License-Identifier: MIT
"""The reference archetypes and the operational templates built from them."""
import json
import pathlib
import re

from aom import (A, ITEMS, C, CODED, DV, E, SLOT, CKM_SLOT, PARTY_REF, STAR, Archetype,
                 begin_terms, end_terms, instantiate, drop, occurrences, existence,
                 fill, find, keep_open)

REL = r"openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP\.%s(-[a-zA-Z0-9_]+)*\.v1"
ANY_CLUSTER = r".*"


def LOCAL_SLOT(name):
    """The include pattern of a slot for one of this repository's demographic clusters."""
    return r"openEHR-DEMOGRAPHIC-CLUSTER\.%s(-[a-zA-Z0-9_]+)*\.v1" % name


# The external code systems the term bindings use: terminology id -> canonical URL. An HL7 code
# system's terminology id is its own id, the last segment of its canonical URL.
TERMINOLOGY = {
    "LOINC": "http://loinc.org",
    "v2-0203": "http://terminology.hl7.org/CodeSystem/v2-0203",
    "administrative-gender": "http://hl7.org/fhir/administrative-gender",
    "name-use": "http://hl7.org/fhir/name-use",
    "address-use": "http://hl7.org/fhir/address-use",
    "contact-point-use": "http://hl7.org/fhir/contact-point-use",
    "organization-type": "http://terminology.hl7.org/CodeSystem/organization-type",
    "device-nametype": "http://hl7.org/fhir/device-nametype",
    "device-status": "http://hl7.org/fhir/device-status",
    "location-physical-type": "http://terminology.hl7.org/CodeSystem/location-physical-type",
    "location-status": "http://hl7.org/fhir/location-status",
    "name-assembly-order": "http://terminology.hl7.org/CodeSystem/name-assembly-order",
    "v3-MaritalStatus": "http://terminology.hl7.org/CodeSystem/v3-MaritalStatus",
    "care-team-status": "http://hl7.org/fhir/care-team-status",
    "group-type": "http://hl7.org/fhir/group-type",
}


def fhir(what):
    return "the HL7 FHIR R4 (4.0.1) %s (https://hl7.org/fhir/R4/)" % what


CKM_V0 = ("the openEHR CKM demographic drafts (openEHR-DEMOGRAPHIC-PERSON.person.v0, "
          "PERSON.person-patient.v0, PARTY_IDENTITY.person_name.v0, ROLE.individual_provider.v0, "
          "CAPABILITY.individual_credentials.v0)")


def archetype(archetype_id, uid, build, description, bindings=None):
    for tid in bindings or {}:
        if tid not in TERMINOLOGY:
            raise ValueError("%s binds to %s, which TERMINOLOGY does not list" % (archetype_id, tid))
    begin_terms()
    definition = build()
    terms = end_terms()
    for tid, codes in (bindings or {}).items():
        if tid == "LOINC":
            continue
        for code, target in codes.items():
            # An HL7 binding repeats the code the term's description names: "… code male."
            if not re.search(r"\b(?:code|use|AddressUse) %s\." % re.escape(target), terms[code][1]):
                raise ValueError("%s binds %s to %s::%s, which its description does not name"
                                 % (archetype_id, code, tid, target))
    return Archetype(archetype_id, definition, terms, uid=uid,
                     description=description, bindings=bindings)


def electronic_contact(code_contact, code_address, code_tree, code_slot, coded_use=False):
    """A CONTACT that holds electronic addresses, each a CKM electronic communication cluster."""
    attrs = []
    if coded_use:
        attrs.append(A("name", _contact_use() + [DV("DV_TEXT")]))
    attrs.append(A("addresses", [
        C("ADDRESS", code_address, "Electronic communication",
          "An electronic address, such as a telephone number, an email address or a URL.", [
              A("details", [C("ITEM_TREE", code_tree, "Electronic communication details",
                              "The structure that holds the electronic address.", [
                                  ITEMS(SLOT("CLUSTER", code_slot, "Electronic communication",
                                             "The electronic address.",
                                             [CKM_SLOT("electronic_communication")], occ=(1, 1)),
                                        card=(1, 1, False, False))])])],
          occ=(0, STAR))], card=(1, STAR, False, False)))
    return C("CONTACT", code_contact, "Contact",
             "A group of addresses at which the party can be reached for one purpose, with the period in which they are valid.",
             attrs, occ=(0, STAR))


def _contact_use():
    return [CODED(
        ("at0047", "Home", "The addresses of the party's home. Corresponds to FHIR use home."),
        ("at0048", "Work", "The addresses at which the party works. Corresponds to FHIR use work."),
        ("at0049", "Temporary", "Addresses in use for a limited period. Corresponds to FHIR use temp."),
        ("at0050", "Old", "Addresses that are no longer in use. Corresponds to FHIR use old."),
        ("at0051", "Billing", "Addresses for invoices and payment. Corresponds to FHIR AddressUse billing."),
    )]


def _address_parts(parts):
    """The street name and house number of a postal address, beside its CKM address cluster:
    parts are the codes of Street name, House number, House number letter and House number
    addition."""
    street, number, letter, addition = parts
    return [
        E(street, "Street name", "The name of the street, without the house number.", [DV("DV_TEXT")],
          comment="Corresponds to the FHIR iso21090-ADXP-streetName extension on Address.line."),
        E(number, "House number", "The number of the building on the street, without its letter or addition.",
          [DV("DV_TEXT")], comment="Corresponds to the FHIR iso21090-ADXP-houseNumber extension on Address.line."),
        E(letter, "House number letter", "A letter that follows the house number, such as the A of 12A.",
          [DV("DV_TEXT")],
          comment="Corresponds, with the house number addition, to the FHIR iso21090-ADXP-buildingNumberSuffix extension on Address.line."),
        E(addition, "House number addition", "Further text that follows the house number and its letter, such as a flat or a floor.",
          [DV("DV_TEXT")],
          comment="Corresponds, with the house number letter, to the FHIR iso21090-ADXP-buildingNumberSuffix extension on Address.line."),
    ]


def postal_and_electronic_contact(code, description, uses, comment, postal, electronic, parts):
    """A CONTACT named by its use that holds postal addresses, each a CKM address cluster with
    the street name and house number beside it, and electronic addresses, each a CKM electronic
    communication cluster. postal and electronic are the codes of the ADDRESS, its ITEM_TREE and
    its slot; parts the codes of the street name and house number elements."""
    return C("CONTACT", code, "Contact", description, [
        A("name", uses + [DV("DV_TEXT")]),
        A("addresses", [
            C("ADDRESS", postal[0], "Postal address", "A physical or postal address.", [
                A("details", [C("ITEM_TREE", postal[1], "Postal address details",
                                "The structure that holds the address.", [
                    ITEMS(SLOT("CLUSTER", postal[2], "Address", "The address.",
                               [CKM_SLOT("address")], occ=(1, 1)), *_address_parts(parts),
                          card=(1, STAR, False, False))])])],
              occ=(0, STAR)),
            C("ADDRESS", electronic[0], "Electronic communication",
              "An electronic address, such as a telephone number or an email address.", [
                A("details", [C("ITEM_TREE", electronic[1], "Electronic communication details",
                                "The structure that holds the electronic address.", [
                    ITEMS(SLOT("CLUSTER", electronic[2], "Electronic communication", "The electronic address.",
                               [CKM_SLOT("electronic_communication")], occ=(1, 1)),
                          card=(1, 1, False, False))])])],
              occ=(0, STAR))], card=(1, STAR, False, False))],
        occ=(0, STAR), comment=comment)


# ---------------------------------------------------------------- EHR_STATUS and FOLDER

_GENERIC_REFERENCES = ("CKM publishes no archetype for this class. The archetype id is the one EHRbase gives an "
                       "instance of it by default, so a template on it validates what a CDR creates.")


def _any_item_tree(text, about):
    """The details of an EHR_STATUS or a FOLDER: an ITEM_TREE, either open (at0001) or one
    an archetype defines (the slot at0002)."""
    return [
        C("ITEM_TREE", "at0001", text, "Further details about the %s, as a tree of items." % about, occ=(0, 1)),
        SLOT("ITEM_TREE", "at0002", "Archetyped %s" % text.lower(),
             "Further details about the %s, as a tree of items that an archetype defines." % about,
             [r"openEHR-EHR-ITEM_TREE\..+"]),
    ]


def _ehr_status():
    return C("EHR_STATUS", "at0000", "EHR Status",
             "The status of an EHR: its subject, whether it may be queried and modified, and other details.", [
        A("other_details", _any_item_tree("Other details", "EHR status"), existence=(0, 1)),
    ])


EHR_STATUS = archetype("openEHR-EHR-EHR_STATUS.generic.v1", "f06767d8-6671-404e-b273-73728ea33e96", _ehr_status, {
    "purpose": "To give an EHR_STATUS the archetype id a CDR gives it by default, with any ITEM_TREE as its other details, plain or defined by an archetype.",
    "use": "Use for the EHR_STATUS of an EHR that needs no structure beyond the Reference Model's: its subject, whether it is queryable and modifiable, and other details left open.",
    "misuse": "Not for data about the patient: record clinical data in compositions and who the patient is in a demographic service. Not where the other details must follow one structure: fill the slot with that structure's ITEM_TREE archetype in a template, or specialise this archetype.",
    "keywords": ["EHR status", "subject", "queryable", "modifiable"],
    "references": _GENERIC_REFERENCES,
})


def _folder():
    return C("FOLDER", "at0000", "Folder",
             "A folder that groups versioned items of an EHR, and further folders.", [
        A("details", _any_item_tree("Details", "folder"), existence=(0, 1)),
    ])


FOLDER = archetype("openEHR-EHR-FOLDER.generic.v1", "335b7782-4722-4d80-bb13-259da8f06eea", _folder, {
    "purpose": "To give a FOLDER the archetype id a CDR gives it by default, with any ITEM_TREE as its details, plain or defined by an archetype, and any sub-folders and items.",
    "use": "Use for a folder of an EHR's directory, or of a demographic service's, that needs no structure beyond the Reference Model's.",
    "misuse": "Not where a folder's details must follow one structure: fill the slot with that structure's ITEM_TREE archetype in a template, or specialise this archetype. Not where its sub-folders or items have a structure of their own: specialise this archetype or author another.",
    "keywords": ["folder", "directory", "episode", "grouping"],
    "references": _GENERIC_REFERENCES,
})


# ---------------------------------------------------------------- PERSON

def _person():
    return C("PERSON", "at0000", "Person",
             "A human being recorded as a party in a demographic service, independent of any role the person plays.", [
        A("details", [C("ITEM_TREE", "at0001", "Details",
                        "Data about the person other than names and contacts.", [ITEMS(
            E("at0002", "Identifier",
              "An identifier issued for the person, such as a patient number, a pseudonym, a national person number, a passport number or a professional registration number.",
              [DV("DV_IDENTIFIER")], occ=(0, STAR),
              comment="Record the kind of identifier in type (for example a code of HL7 v2 table 0203: MR, PI, ANON, NI, PPN, DL, PRN, NPI, LN), the authority whose scheme it belongs to in issuer, and the organisation that assigned it in assigner. Corresponds to FHIR Patient.identifier and Practitioner.identifier."),
            E("at0003", "Date of birth", "The date on which the person was born.",
              [DV("DV_DATE")],
              comment="A partial date, such as the year alone, may be recorded. Corresponds to FHIR birthDate."),
            E("at0004", "Administrative gender",
              "The gender of the person used for administrative purposes.",
              [CODED(
                  ("at0005", "Male", "Male. FHIR AdministrativeGender code male."),
                  ("at0006", "Female", "Female. FHIR AdministrativeGender code female."),
                  ("at0007", "Other", "Other than male or female. FHIR AdministrativeGender code other."),
                  ("at0008", "Unknown", "The gender is not known. FHIR AdministrativeGender code unknown."))],
              comment="The four codes match FHIR AdministrativeGender one to one. It is not an observation of sex or of gender identity; those belong in the health record."),
            E("at0009", "Deceased", "Whether the person is known to have died.",
              [DV("DV_BOOLEAN")], comment="Corresponds to FHIR deceasedBoolean."),
            E("at0010", "Date and time of death", "When the person died, as precisely as it is known.",
              [DV("DV_DATE_TIME")], comment="Corresponds to FHIR deceasedDateTime."),
            E("at0011", "Marital status", "The person's marital or civil status.",
              [CODED(
                  ("at0012", "Annulled", "The marriage was declared never to have existed. HL7 v3 MaritalStatus code A."),
                  ("at0013", "Divorced", "The marriage was dissolved. HL7 v3 MaritalStatus code D."),
                  ("at0014", "Interlocutory", "A divorce is subject to a final decree. HL7 v3 MaritalStatus code I."),
                  ("at0015", "Legally separated", "Legally separated. HL7 v3 MaritalStatus code L."),
                  ("at0016", "Married", "A current marriage contract is active. HL7 v3 MaritalStatus code M."),
                  ("at0017", "Polygamous", "More than one current spouse. HL7 v3 MaritalStatus code P."),
                  ("at0018", "Never married", "No marriage contract has ever been entered. HL7 v3 MaritalStatus code S."),
                  ("at0019", "Domestic partner", "A person declares that a domestic partner relationship exists. HL7 v3 MaritalStatus code T."),
                  ("at0020", "Unmarried", "Currently not in a marriage contract. HL7 v3 MaritalStatus code U."),
                  ("at0021", "Widowed", "The spouse has died. HL7 v3 MaritalStatus code W.")),
               DV("DV_TEXT")],
              comment="The codes are those of the FHIR R4 marital-status value set. Corresponds to FHIR Patient.maritalStatus."),
            E("at0022", "Multiple birth",
              "Whether the person was born as part of a multiple birth, or the person's position in the birth order.",
              [DV("DV_BOOLEAN"), DV("DV_COUNT")],
              comment="Record a Boolean, or a count for the birth order. Corresponds to FHIR multipleBirth[x]."),
            SLOT("CLUSTER", "at0023", "Place of birth", "The place where the person was born.",
                 [CKM_SLOT("address")], comment="Corresponds to the FHIR patient-birthPlace extension."),
            C("CLUSTER", "at0024", "Qualification",
              "A qualification, licence or certification the person holds, such as a professional registration or an academic degree.", [
                  ITEMS(
                      E("at0025", "Qualification", "The name or code of the qualification.",
                        [DV("DV_TEXT")], occ=(1, 1),
                        comment="Coding is preferred, for example with HL7 v2 table 0360 or a national register's codes."),
                      E("at0026", "Qualification identifier", "An identifier of the qualification, such as a registration number.",
                        [DV("DV_IDENTIFIER")], occ=(0, STAR)),
                      E("at0027", "Issuer", "The organisation that issued the qualification.", [DV("DV_TEXT")]),
                      E("at0028", "Period of validity", "The period in which the qualification is valid.",
                        [DV("DV_INTERVAL<DV_DATE>")]))],
              occ=(0, STAR), comment="Corresponds to FHIR Practitioner.qualification."),
            SLOT("CLUSTER", "at0029", "Contact person",
                 "A person to contact about this person, such as next of kin or an emergency contact.",
                 [CKM_SLOT("person")], occ=(0, STAR),
                 comment="Record how the contact relates to this person in the cluster's Role element, for example with HL7 v2 table 0131 (C emergency contact, N next of kin). Corresponds to FHIR Patient.contact."),
            SLOT("CLUSTER", "at0030", "Additional details",
                 "Further details about the person that a particular use needs.",
                 [ANY_CLUSTER], occ=(0, STAR)),
            E("at0059", "Nationality", "A country of which the person is a national.", [DV("DV_TEXT")], occ=(0, STAR),
              comment="Coding with ISO 3166-1 alpha-2 country codes, terminology id ISO_3166-1, is preferred. Corresponds to the FHIR patient-nationality extension, its code."),
            E("at0060", "Religion or belief", "A religion or a belief the person declares.", [DV("DV_TEXT")], occ=(0, STAR),
              comment="Coding is preferred, for example with HL7 v3 ReligiousAffiliation. A religious or philosophical belief is sensitive personal data in many jurisdictions, such as under the GDPR, Art. 9(1). Corresponds to the FHIR patient-religion extension."))])], existence=(0, 1)),
        A("identities", [
            C("PARTY_IDENTITY", "at0031", "Person name", "A name by which the person is known.", [
                A("name", [CODED(
                    ("at0032", "Usual", "The name the person is usually known by. FHIR NameUse code usual."),
                    ("at0033", "Official", "The name registered officially, such as on a birth certificate or passport. FHIR NameUse code official."),
                    ("at0034", "Temporary", "A name used for a limited period. FHIR NameUse code temp."),
                    ("at0035", "Nickname", "An informal name the person uses. FHIR NameUse code nickname."),
                    ("at0036", "Anonymous", "A name used to keep the person anonymous. FHIR NameUse code anonymous."),
                    ("at0037", "Old", "A name no longer in use. FHIR NameUse code old."),
                    ("at0038", "Maiden", "A name used before marriage. FHIR NameUse code maiden.")),
                    DV("DV_TEXT")]),
                A("details", [C("ITEM_TREE", "at0039", "Name details", "The name and its parts.", [ITEMS(
                    E("at0040", "Full name", "The whole name, as it is displayed.", [DV("DV_TEXT")],
                      comment="Corresponds to FHIR HumanName.text."),
                    SLOT("CLUSTER", "at0041", "Structured name", "The name in its parts.",
                         [CKM_SLOT("structured_name")]),
                    E("at0042", "Period of use", "The period in which the name was or is in use.",
                      [DV("DV_INTERVAL<DV_DATE>")], comment="Corresponds to FHIR HumanName.period."),
                    E("at0061", "Initials", "The initials of the person's given names.", [DV("DV_TEXT")],
                      comment="Corresponds to a FHIR HumanName.given marked with the iso21090-EN-qualifier extension, code IN."),
                    E("at0062", "Call name", "The given name by which the person is called, where it differs from the given names.",
                      [DV("DV_TEXT")],
                      comment="Corresponds to a FHIR HumanName.given marked with the iso21090-EN-qualifier extension, code CL."),
                    E("at0063", "Own prefix", "The prefix of the person's own family name, such as van or de.",
                      [DV("DV_TEXT")], comment="Corresponds to the FHIR humanname-own-prefix extension."),
                    E("at0064", "Own family name",
                      "The person's own family name, without its prefix: the name given at birth or by law, not taken from a partner.",
                      [DV("DV_TEXT")], comment="Corresponds to the FHIR humanname-own-name extension."),
                    E("at0065", "Partner prefix", "The prefix of the family name of the person's partner, where the person uses that name.",
                      [DV("DV_TEXT")], comment="Corresponds to the FHIR humanname-partner-prefix extension."),
                    E("at0066", "Partner family name",
                      "The family name of the person's partner, without its prefix, where the person uses that name.",
                      [DV("DV_TEXT")], comment="Corresponds to the FHIR humanname-partner-name extension."),
                    E("at0067", "Name assembly order",
                      "The order in which the person's own family name and the partner's are combined into the family name the person uses.",
                      [CODED(
                          ("at0068", "Own name", "The person's own family name only. HL7 name-assembly-order code NL1."),
                          ("at0069", "Partner name", "The partner's family name only. HL7 name-assembly-order code NL2."),
                          ("at0070", "Partner name followed by maiden name", "The partner's family name, followed by the person's own. HL7 name-assembly-order code NL3."),
                          ("at0071", "Own name followed by partner name", "The person's own family name, followed by the partner's. HL7 name-assembly-order code NL4."))],
                      comment="The codes match the HL7 name-assembly-order code system that the FHIR humanname-assembly-order extension uses."))])])],
              occ=(0, STAR),
              comment="The name of the PARTY_IDENTITY is its purpose: the use of the name. The codes match FHIR NameUse."),
            C("PARTY_IDENTITY", "at0043", "Pseudonym",
              "A designation by which the person is known in place of a name.", [
                A("details", [C("ITEM_TREE", "at0044", "Pseudonym details", "The pseudonym.", [ITEMS(
                    E("at0045", "Pseudonym",
                      "A designation that does not by itself identify the person, such as a patient number or a randomly assigned label.",
                      [DV("DV_TEXT")], occ=(1, 1)))])])],
              occ=(0, STAR),
              comment="For a person whose name is held elsewhere, for example where the identity is kept apart from the health record.")],
          card=(1, STAR, False, False)),
        A("contacts", [postal_and_electronic_contact(
            "at0046", "A group of addresses at which the person can be reached for one purpose, with the period in which they are valid.",
            _contact_use(),
            "The name of the CONTACT is its purpose. The codes match FHIR AddressUse and ContactPointUse; the CONTACT's time_validity is the period of use.",
            ("at0052", "at0053", "at0054"), ("at0055", "at0056", "at0057"),
            ("at0072", "at0073", "at0074", "at0075"))],
          existence=(0, 1)),
        A("relationships", [SLOT("PARTY_RELATIONSHIP", "at0058", "Relationship",
                                 "A relationship the person holds to another party.",
                                 [REL % "care_relationship", REL % "party_membership",
                                  REL % "role_assignment", REL % "acting_on_behalf"], occ=(0, STAR))],
          existence=(0, 1)),
        A("languages", [DV("DV_TEXT", occ=(0, STAR))], existence=(0, 1), card=(0, STAR, True, False)),
    ])


PERSON = archetype("openEHR-DEMOGRAPHIC-PERSON.person.v1", "bed1d1ae-9a34-44ef-818d-cdea610c0d64", _person, {
    "purpose": "To record a person as a party in a demographic service: the person's identifiers, names, birth and death, administrative gender, nationality, religion or belief and contacts, and the relationships the person holds to other parties.",
    "use": "Use for any person a demographic service holds: a patient, a care provider, a contact person. The archetype carries no role: a template selects what a use needs, such as a patient or a care provider. Names are PARTY_IDENTITYs; identifiers issued for the person go in details. A person's relationships to care providers, care teams, organisations and roles are PARTY_RELATIONSHIP archetypes in the relationships slot.",
    "misuse": "Not for clinical observations about the person, such as sex, gender identity, ethnicity or occupation: record those in the health record. Not for an organisation, a group or a device: use ORGANISATION, GROUP or AGENT archetypes.",
    "keywords": ["person", "patient", "care provider", "name", "identifier", "date of birth", "gender", "contact", "demographics"],
    "references": "Structure derived from %s. Names, addresses, telecom and contact persons use the published CKM clusters openEHR-EHR-CLUSTER.structured_name.v1, address.v1, electronic_communication.v1 and person.v1. Aligned with %s, and with its extensions patient-nationality, patient-religion, humanname-own-prefix, humanname-own-name, humanname-partner-prefix, humanname-partner-name, humanname-assembly-order and iso21090-EN-qualifier. The coded lists are bound to the HL7 code systems they mirror." % (CKM_V0, fhir("resources Patient, Practitioner and RelatedPerson")),
}, bindings={
    "administrative-gender": {"at0005": "male", "at0006": "female", "at0007": "other", "at0008": "unknown"},
    "v3-MaritalStatus": {"at0012": "A", "at0013": "D", "at0014": "I", "at0015": "L", "at0016": "M", "at0017": "P", "at0018": "S", "at0019": "T", "at0020": "U", "at0021": "W"},
    "name-use": {"at0032": "usual", "at0033": "official", "at0034": "temp", "at0035": "nickname", "at0036": "anonymous", "at0037": "old", "at0038": "maiden"},
    "address-use": {"at0047": "home", "at0048": "work", "at0049": "temp", "at0050": "old", "at0051": "billing"},
    "name-assembly-order": {"at0068": "NL1", "at0069": "NL2", "at0070": "NL3", "at0071": "NL4"},
})


# ---------------------------------------------------------------- ROLE

def _role():
    return C("ROLE", "at0000", "Role",
             "A function that actors perform, such as care provider, patient or administrator, with the capabilities that come with it.", [
        A("details", [C("ITEM_TREE", "at0001", "Details", "Data about the role.", [ITEMS(
            E("at0002", "Role code", "A code or name for the function.", [DV("DV_TEXT")], occ=(0, STAR),
              comment="Coding is preferred, for example with the FHIR practitioner-role codes, a SNOMED CT occupation or a local code. Corresponds to FHIR PractitionerRole.code."),
            E("at0003", "Specialty", "A specialty within the function.", [DV("DV_TEXT")], occ=(0, STAR),
              comment="Corresponds to FHIR PractitionerRole.specialty."),
            E("at0004", "Description", "A description of the function.", [DV("DV_TEXT")]),
            E("at0005", "Identifier", "An identifier of the role, such as its code in another system.",
              [DV("DV_IDENTIFIER")], occ=(0, STAR)),
            E("at0006", "Active", "Whether the role is in use.", [DV("DV_BOOLEAN")],
              comment="Corresponds to FHIR PractitionerRole.active. The period of validity is the ROLE's time_validity."),
            SLOT("CLUSTER", "at0007", "Additional details", "Further details about the role that a particular use needs.",
                 [ANY_CLUSTER], occ=(0, STAR)))])], existence=(0, 1)),
        A("identities", [C("PARTY_IDENTITY", "at0008", "Role name", "The name by which the role is known.", [
            A("details", [C("ITEM_TREE", "at0009", "Name details", "The name.", [ITEMS(
                E("at0010", "Name", "The name of the role, as it is displayed.", [DV("DV_TEXT")], occ=(1, 1)))])])],
            occ=(1, STAR))], card=(1, STAR, False, False)),
        A("capabilities", [C("CAPABILITY", "at0011", "Capability",
                             "Something an actor in the role is permitted or able to do.", [
            A("credentials", [C("ITEM_TREE", "at0012", "Credentials", "What the capability grants and requires.", [ITEMS(
                E("at0013", "Permission", "A permission the capability grants, such as an access scope.",
                  [DV("DV_TEXT")], occ=(0, STAR),
                  comment="For example a SMART on openEHR scope, or a local permission code."),
                E("at0014", "Required qualification", "A qualification an actor needs to exercise the capability.",
                  [DV("DV_TEXT")], occ=(0, STAR)),
                E("at0015", "Description", "A description of the capability.", [DV("DV_TEXT")]))])])],
            occ=(0, STAR),
            comment="The name of the CAPABILITY is the capability. Its time_validity is the period in which it holds.")],
          existence=(0, 1)),
        A("contacts", [electronic_contact("at0016", "at0017", "at0018", "at0019")], existence=(0, 1)),
    ])


ROLE = archetype("openEHR-DEMOGRAPHIC-ROLE.role.v1", "0bc0d565-be8b-4093-abcd-8af2a3e60e36", _role, {
    "purpose": "To record a function that actors perform, such as care provider, patient or administrator, with the capabilities it brings and the period in which it holds.",
    "use": "Use for a role in a demographic service. A role may be held by one actor, named in its performer, or be shared: a service may keep one ROLE per function and record who holds it as a role assignment relationship from the actor. Capabilities name what the role permits, such as access scopes, and what it requires.",
    "misuse": "Not for a person's own qualifications or registrations: record those on the PERSON. Not for the relationship between a patient and a care provider: use a care relationship.",
    "keywords": ["role", "function", "capability", "permission", "practitioner role", "demographics"],
    "references": "Derived from the CKM drafts openEHR-DEMOGRAPHIC-ROLE.individual_provider.v0 and CAPABILITY.individual_credentials.v0. Aligned with %s." % fhir("resource PractitionerRole"),
})


# ---------------------------------------------------------------- AGENT

def _agent():
    return C("AGENT", "at0000", "Agent",
             "A non-human actor, such as a software application, a device or a service, that takes part in care or in the exchange of records.", [
        A("details", [C("ITEM_TREE", "at0001", "Details", "Data about the agent.", [ITEMS(
            E("at0002", "Identifier",
              "An identifier of the agent, such as a client id, a serial number or a unique device identifier.",
              [DV("DV_IDENTIFIER")], occ=(0, STAR), comment="Corresponds to FHIR Device.identifier."),
            E("at0003", "Agent type", "The kind of agent.",
              [CODED(("at0004", "Software application", "A program that acts, such as a clinical application or an integration engine."),
                     ("at0005", "Device", "A physical device, such as a medical device or a monitor."),
                     ("at0006", "Service", "A service that acts on its own, such as a scheduled job or a remote system.")),
               DV("DV_TEXT")], comment="Corresponds to FHIR Device.type."),
            E("at0007", "Description", "A description of the agent.", [DV("DV_TEXT")]),
            E("at0008", "Manufacturer", "The organisation that makes or publishes the agent.", [DV("DV_TEXT")],
              comment="Corresponds to FHIR Device.manufacturer."),
            E("at0009", "Model", "The model or product name.", [DV("DV_TEXT")],
              comment="Corresponds to FHIR Device.modelNumber."),
            E("at0010", "Version", "A version of the agent or of one of its components.", [DV("DV_TEXT")],
              occ=(0, STAR), comment="Corresponds to FHIR Device.version."),
            E("at0011", "Status", "Whether the agent is in use.",
              [CODED(("at0012", "Active", "The agent is in use. FHIR FHIRDeviceStatus code active."),
                     ("at0013", "Inactive", "The agent is not in use. FHIR FHIRDeviceStatus code inactive."),
                     ("at0014", "Entered in error", "The agent was recorded in error. FHIR FHIRDeviceStatus code entered-in-error."),
                     ("at0015", "Unknown", "It is not known whether the agent is in use. FHIR FHIRDeviceStatus code unknown."))],
              comment="The codes match FHIR R4 FHIRDeviceStatus."),
            SLOT("CLUSTER", "at0016", "Device details", "Details of the medical device, when the agent is one.",
                 [CKM_SLOT("device")]),
            SLOT("CLUSTER", "at0017", "Additional details", "Further details about the agent that a particular use needs.",
                 [ANY_CLUSTER], occ=(0, STAR)))])], existence=(0, 1)),
        A("identities", [C("PARTY_IDENTITY", "at0018", "Agent name", "A name by which the agent is known.", [
            A("name", [CODED(
                ("at0019", "User-friendly name", "The name users know the agent by. FHIR DeviceNameType code user-friendly-name."),
                ("at0020", "Manufacturer name", "The name the manufacturer gives the agent. FHIR DeviceNameType code manufacturer-name."),
                ("at0021", "Model name", "The name of the model. FHIR DeviceNameType code model-name."),
                ("at0022", "Other", "Another kind of name. FHIR DeviceNameType code other.")),
                DV("DV_TEXT")]),
            A("details", [C("ITEM_TREE", "at0023", "Name details", "The name.", [ITEMS(
                E("at0024", "Name", "The name of the agent, as it is displayed.", [DV("DV_TEXT")], occ=(1, 1)))])])],
            occ=(1, STAR), comment="The name of the PARTY_IDENTITY is the kind of name. The codes match FHIR R4 DeviceNameType.")],
          card=(1, STAR, False, False)),
        A("contacts", [electronic_contact("at0025", "at0026", "at0027", "at0028")], existence=(0, 1)),
        A("relationships", [SLOT("PARTY_RELATIONSHIP", "at0029", "Relationship",
                                 "A relationship the agent holds to another party.",
                                 [REL % "acting_on_behalf", REL % "party_membership", REL % "role_assignment"],
                                 occ=(0, STAR))], existence=(0, 1)),
    ])


AGENT = archetype("openEHR-DEMOGRAPHIC-AGENT.agent.v1", "a34ba558-6111-48f0-b29e-60625ceb908b", _agent, {
    "purpose": "To record a non-human actor, such as a software application, a device or a service, as a party in a demographic service.",
    "use": "Use for an actor that is not a person, an organisation or a group: an application that commits records, a device that records data, a service that exchanges records. Record the organisation the agent acts for as an acting on behalf relationship. For a medical device, add the CKM Medical device cluster.",
    "misuse": "Not for a person who uses a device or an application. Not for a device as clinical content about a patient, such as an implant: use the CKM Medical device cluster in the health record.",
    "keywords": ["agent", "software", "application", "device", "system", "service", "demographics"],
    "references": "Aligned with %s and the published CKM cluster openEHR-EHR-CLUSTER.device.v1. The coded lists are bound to the HL7 code systems they mirror." % fhir("resource Device"),
}, bindings={
    "device-status": {"at0012": "active", "at0013": "inactive", "at0014": "entered-in-error", "at0015": "unknown"},
    "device-nametype": {"at0019": "user-friendly-name", "at0020": "manufacturer-name", "at0021": "model-name", "at0022": "other"},
})


# ---------------------------------------------------------------- GROUP: care team

def _care_team():
    return C("GROUP", "at0000", "Care team",
             "A group of care providers, and possibly others, who plan and coordinate the care of one or more patients.", [
        A("details", [C("ITEM_TREE", "at0001", "Details", "Data about the care team.", [ITEMS(
            E("at0002", "Identifier", "An identifier of the care team.", [DV("DV_IDENTIFIER")], occ=(0, STAR),
              comment="Corresponds to FHIR CareTeam.identifier."),
            E("at0003", "Status", "The state of the care team.",
              [CODED(("at0004", "Proposed", "The team is planned but not yet active. FHIR CareTeamStatus code proposed."),
                     ("at0005", "Active", "The team is active. FHIR CareTeamStatus code active."),
                     ("at0006", "Suspended", "The team is paused. FHIR CareTeamStatus code suspended."),
                     ("at0007", "Inactive", "The team no longer acts. FHIR CareTeamStatus code inactive."),
                     ("at0008", "Entered in error", "The team was recorded in error. FHIR CareTeamStatus code entered-in-error."))],
              comment="The codes match FHIR R4 CareTeamStatus."),
            E("at0009", "Category", "The kind of care team.",
              [CODED(("at0010", "Event-focused care team", "A team for one event, such as a procedure."),
                     ("at0011", "Encounter-focused care team", "A team for one encounter."),
                     ("at0012", "Episode of care-focused care team", "A team for an episode of care."),
                     ("at0013", "Condition-focused care team", "A team for a condition, such as a chronic disease."),
                     ("at0014", "Longitudinal care-coordination focused care team", "A team that coordinates care over time."),
                     ("at0015", "Home and community based services (HCBS)-focused care team", "A team for home and community based services."),
                     ("at0016", "Clinical research-focused care team", "A team for a clinical research study."),
                     ("at0017", "Public health-focused care team", "A team for a public health purpose.")),
               DV("DV_TEXT")], occ=(0, STAR),
              comment="The codes are those of the FHIR R4 care-team-category value set, bound to LOINC."),
            E("at0018", "Period", "The period in which the team is or was active.", [DV("DV_INTERVAL<DV_DATE_TIME>")],
              comment="Corresponds to FHIR CareTeam.period."),
            E("at0019", "Reason", "Why the team exists, such as the condition it addresses.", [DV("DV_TEXT")],
              occ=(0, STAR), comment="Corresponds to FHIR CareTeam.reasonCode."),
            E("at0020", "Comment", "A note about the team.", [DV("DV_TEXT")], occ=(0, STAR),
              comment="Corresponds to FHIR CareTeam.note."),
            SLOT("CLUSTER", "at0021", "Additional details", "Further details about the team that a particular use needs.",
                 [ANY_CLUSTER], occ=(0, STAR)))])], existence=(0, 1)),
        A("identities", [C("PARTY_IDENTITY", "at0022", "Team name", "The name by which the team is known.", [
            A("details", [C("ITEM_TREE", "at0023", "Name details", "The name.", [ITEMS(
                E("at0024", "Name", "The name of the team, as it is displayed.", [DV("DV_TEXT")], occ=(1, 1)))])])],
            occ=(1, STAR))], card=(1, STAR, False, False)),
        A("contacts", [electronic_contact("at0025", "at0026", "at0027", "at0028")], existence=(0, 1)),
        A("relationships", [SLOT("PARTY_RELATIONSHIP", "at0029", "Relationship",
                                 "The team's membership of an organisation, such as the organisation that manages it.",
                                 [REL % "party_membership"], occ=(0, STAR),
                                 comment="Corresponds to FHIR CareTeam.managingOrganization. Members are not listed here: a member records its membership of the team as a relationship of its own.")],
          existence=(0, 1)),
    ])


CARE_TEAM = archetype("openEHR-DEMOGRAPHIC-GROUP.care_team.v1", "348477f1-b9d4-49e9-b7e1-81d144e12368", _care_team, {
    "purpose": "To record a care team: a group of care providers, and possibly others, who plan and coordinate the care of one or more patients.",
    "use": "Use for a care team as a party in a demographic service. The team's members and patients are not listed in the team: each member records a membership relationship to the team, and each patient a care relationship to it, so the team is the target of both.",
    "misuse": "Not for an organisation with a legal or administrative standing: use an ORGANISATION. Not for a household or another informal group of persons who are not organised around care.",
    "keywords": ["care team", "team", "group", "multidisciplinary team", "demographics"],
    "references": "Aligned with %s; the categories are its care-team-category codes, bound to LOINC, and the statuses are bound to the FHIR code system care-team-status." % fhir("resource CareTeam"),
}, bindings={"care-team-status": {"at0004": "proposed", "at0005": "active", "at0006": "suspended", "at0007": "inactive", "at0008": "entered-in-error"},
            "LOINC": {"at0010": "LA27975-4", "at0011": "LA27976-2", "at0012": "LA27977-0", "at0013": "LA27978-8",
                       "at0014": "LA28865-6", "at0015": "LA28866-4", "at0016": "LA27980-4", "at0017": "LA28867-2"}})


# ---------------------------------------------------------------- ORGANISATION

def _organisation():
    return C("ORGANISATION", "at0000", "Organisation",
             "An organisation with a legal or administrative standing, such as a hospital, a practice, a department of either, an insurer or a public body.", [
        A("details", [C("ITEM_TREE", "at0001", "Details", "Data about the organisation other than names and contacts.", [ITEMS(
            E("at0002", "Identifier",
              "An identifier issued for the organisation, such as a national provider register number, a chamber of commerce number or a tax number.",
              [DV("DV_IDENTIFIER")], occ=(0, STAR),
              comment="Record the kind of identifier in type (for example HL7 v2 table 0203 code XX, organisation identifier), the authority whose scheme it belongs to in issuer, and the organisation that assigned it in assigner. Corresponds to FHIR Organization.identifier."),
            E("at0003", "Organisation type", "The kind of organisation.",
              [CODED(("at0004", "Healthcare provider", "An organisation that provides healthcare services. FHIR organization-type code prov."),
                     ("at0005", "Hospital department", "A department or ward within a hospital. FHIR organization-type code dept."),
                     ("at0006", "Organisational team", "A team of practitioners that performs a specific function within an organisation. FHIR organization-type code team."),
                     ("at0007", "Government", "A political body, such as a national, a regional or a local government. FHIR organization-type code govt."),
                     ("at0008", "Insurance company", "A company that provides insurance, which may include healthcare. FHIR organization-type code ins."),
                     ("at0009", "Payer", "An organisation that processes claims or pays providers on behalf of patients. FHIR organization-type code pay."),
                     ("at0010", "Educational institute", "An institution that provides education or research facilities. FHIR organization-type code edu."),
                     ("at0011", "Religious institution", "An organisation that is part of a religious institution. FHIR organization-type code reli."),
                     ("at0012", "Clinical research sponsor", "A pharmaceutical or clinical research sponsor. FHIR organization-type code crs."),
                     ("at0013", "Community group", "An unincorporated community group. FHIR organization-type code cg."),
                     ("at0014", "Non-healthcare business or corporation", "A registered business or corporation not of another type. FHIR organization-type code bus."),
                     ("at0015", "Other", "Another kind of organisation. FHIR organization-type code other.")),
               DV("DV_TEXT")], occ=(0, STAR),
              comment="The codes match the FHIR R4 organization-type value set. Corresponds to FHIR Organization.type."),
            E("at0016", "Active", "Whether the organisation's record is in use.", [DV("DV_BOOLEAN")],
              comment="Corresponds to FHIR Organization.active."),
            E("at0017", "Description", "A description of the organisation and what it does.", [DV("DV_TEXT")]),
            SLOT("CLUSTER", "at0018", "Contact person",
                 "A person to contact at the organisation, such as for billing or for administration.",
                 [CKM_SLOT("person")], occ=(0, STAR),
                 comment="Record the purpose of the contact in the cluster's Role element, for example with the FHIR contactentity-type codes (BILL, ADMIN, HR, PAYOR, PATINF, PRESS). Corresponds to FHIR Organization.contact."),
            SLOT("CLUSTER", "at0019", "Additional details",
                 "Further details about the organisation that a particular use needs.",
                 [ANY_CLUSTER], occ=(0, STAR)))])], existence=(0, 1)),
        A("identities", [C("PARTY_IDENTITY", "at0020", "Organisation name", "A name by which the organisation is known.", [
            A("name", [CODED(
                ("at0021", "Enterprise name", "The complete name of the organisation, usually the same as its registered name. Corresponds to FHIR Organization.name."),
                ("at0022", "Business name", "A name used for trading. Corresponds to FHIR Organization.alias."),
                ("at0023", "Locally used name", "A name the organisation is known by locally, other than its registered or business name. Corresponds to FHIR Organization.alias."),
                ("at0024", "Abbreviated name", "A short or abbreviated name. Corresponds to FHIR Organization.alias."),
                ("at0025", "Organisational unit/section/division name", "The name of a unit, a section or a division that has an identity of its own within the organisation."),
                ("at0026", "Service location name", "A name of which the location of a service is an important part, such as a mobile unit at a named site."),
                ("at0027", "Other", "A name that is none of the kinds above."),
                ("at0028", "Unknown", "A name of an unknown kind.")),
                DV("DV_TEXT")]),
            A("details", [C("ITEM_TREE", "at0029", "Name details", "The name.", [ITEMS(
                E("at0030", "Name", "The name of the organisation, as it is displayed.", [DV("DV_TEXT")], occ=(1, 1)))])])],
            occ=(1, STAR),
            comment="The name of the PARTY_IDENTITY is the kind of name. The kinds are those of the CKM draft openEHR-DEMOGRAPHIC-PARTY_IDENTITY.organisation_name.v0, from ISO/DTS 27527 provider identification.")],
          card=(1, STAR, False, False)),
        A("contacts", [postal_and_electronic_contact(
            "at0031", "A group of addresses at which the organisation can be reached for one purpose, with the period in which they are valid.",
            [CODED(("at0032", "Work", "The addresses at which the organisation works and can be reached. Corresponds to FHIR use work."),
                   ("at0033", "Temporary", "Addresses in use for a limited period. Corresponds to FHIR use temp."),
                   ("at0034", "Old", "Addresses that are no longer in use. Corresponds to FHIR use old."),
                   ("at0035", "Billing", "Addresses for invoices and payment. Corresponds to FHIR AddressUse billing."))],
            "The name of the CONTACT is its purpose. The codes match FHIR AddressUse and ContactPointUse, without home, which FHIR does not allow for an organisation; the CONTACT's time_validity is the period of use. Corresponds to FHIR Organization.address and Organization.telecom.",
            ("at0036", "at0037", "at0038"), ("at0039", "at0040", "at0041"),
            ("at0043", "at0044", "at0045", "at0046"))],
          existence=(0, 1)),
        A("relationships", [SLOT("PARTY_RELATIONSHIP", "at0042", "Relationship",
                                 "A relationship the organisation holds to another party, such as the organisation it is part of.",
                                 [REL % "part_of", REL % "party_membership", REL % "role_assignment"], occ=(0, STAR),
                                 comment="An organisation records the organisation it is part of, not its parts: a department holds its relationship to its hospital.")],
          existence=(0, 1)),
    ])


ORGANISATION = archetype("openEHR-DEMOGRAPHIC-ORGANISATION.organisation.v1", "f98a21dc-0e98-427c-a5fc-a8512dd98e66", _organisation, {
    "purpose": "To record an organisation as a party in a demographic service: its identifiers, names, type, contacts and contact persons, and the relationships it holds to other parties, such as the organisation it is part of.",
    "use": "Use for any organisation with a legal or administrative standing that a demographic service holds: a hospital, a practice, a department or a ward, a laboratory, an insurer, a public body. Names are PARTY_IDENTITYs named by their kind; identifiers go in details. A part of an organisation records the organisation it is part of as a part of relationship, so a hierarchy is read from its smallest parts upwards.",
    "misuse": "Not for an informal or functional group of parties, such as a care team or a household: use a GROUP. Not for the location where care takes place, such as a room or a bed. Not for an organisation mentioned in clinical content: use the CKM Organisation cluster in the health record.",
    "keywords": ["organisation", "organization", "healthcare provider", "hospital", "department", "practice", "insurer", "demographics"],
    "references": "Structure derived from the openEHR CKM demographic drafts openEHR-DEMOGRAPHIC-ORGANISATION.organisation.v0 and PARTY_IDENTITY.organisation_name.v0, after ISO/DTS 27527:2007 Provider Identification. Addresses, telecom and contact persons use the published CKM clusters openEHR-EHR-CLUSTER.address.v1, electronic_communication.v1 and person.v1. Aligned with %s. The coded lists are bound to the HL7 code systems they mirror." % fhir("resource Organization"),
}, bindings={
    "organization-type": {"at0004": "prov", "at0005": "dept", "at0006": "team", "at0007": "govt", "at0008": "ins", "at0009": "pay", "at0010": "edu", "at0011": "reli", "at0012": "crs", "at0013": "cg", "at0014": "bus", "at0015": "other"},
    "address-use": {"at0032": "work", "at0033": "temp", "at0034": "old", "at0035": "billing"},
})


# ---------------------------------------------------------------- GROUP

def _group():
    return C("GROUP", "at0000", "Group",
             "A group of parties that is formed for a purpose but has no legal or administrative standing of its own, such as a household, a patient cohort or a team.", [
        A("details", [C("ITEM_TREE", "at0001", "Details", "Data about the group.", [ITEMS(
            E("at0002", "Identifier", "An identifier of the group.", [DV("DV_IDENTIFIER")], occ=(0, STAR),
              comment="Corresponds to FHIR Group.identifier."),
            E("at0003", "Member type", "The kind of party the members of the group are.",
              [CODED(("at0004", "Person", "The members are persons, such as patients or relatives. FHIR GroupType code person."),
                     ("at0005", "Practitioner", "The members are care providers. FHIR GroupType code practitioner."),
                     ("at0006", "Device", "The members are devices or other agents. FHIR GroupType code device.")),
               DV("DV_TEXT")],
              comment="The codes are those of FHIR R4 GroupType whose members can be parties; animal, medication and substance are not. Record a group of mixed kinds as text. Corresponds to FHIR Group.type."),
            E("at0007", "Kind of group", "What the group is, such as a household, a ward team or a study cohort.",
              [DV("DV_TEXT")], comment="Coding is preferred, for example with SNOMED CT. Corresponds to FHIR Group.code."),
            E("at0008", "Actual", "Whether the group stands for particular parties (true) or describes by its characteristics the parties that may belong to it (false).",
              [DV("DV_BOOLEAN")], comment="Corresponds to FHIR Group.actual. Members of an actual group record their membership of it themselves."),
            E("at0009", "Active", "Whether the group's record is in use.", [DV("DV_BOOLEAN")],
              comment="Corresponds to FHIR Group.active."),
            E("at0010", "Description", "A description of the group and its purpose.", [DV("DV_TEXT")]),
            E("at0011", "Number of members", "How many members the group has, or had when this was recorded.",
              [DV("DV_COUNT")], comment="Corresponds to FHIR Group.quantity."),
            C("CLUSTER", "at0012", "Characteristic",
              "A trait that the members of the group share, or that no member has.", [
                  ITEMS(
                      E("at0013", "Characteristic", "The trait, such as an age band, a diagnosis or a place of residence.",
                        [DV("DV_TEXT")], occ=(1, 1), comment="Coding is preferred. Corresponds to FHIR Group.characteristic.code."),
                      E("at0014", "Value", "The value the members have for the trait.",
                        [DV("DV_TEXT"), DV("DV_BOOLEAN"), DV("DV_QUANTITY"), DV("DV_INTERVAL<DV_QUANTITY>")], occ=(1, 1),
                        comment="Corresponds to FHIR Group.characteristic.value[x], whose CodeableConcept is text here and whose Range is an interval of quantities."),
                      E("at0015", "Exclude", "Whether the group holds the parties that do not have the trait (true) rather than those that do (false).",
                        [DV("DV_BOOLEAN")], comment="Corresponds to FHIR Group.characteristic.exclude."),
                      E("at0016", "Period", "The period in which the trait applies.", [DV("DV_INTERVAL<DV_DATE_TIME>")],
                        comment="Corresponds to FHIR Group.characteristic.period."))],
              occ=(0, STAR), comment="Corresponds to FHIR Group.characteristic."),
            SLOT("CLUSTER", "at0017", "Additional details", "Further details about the group that a particular use needs.",
                 [ANY_CLUSTER], occ=(0, STAR)))])], existence=(0, 1)),
        A("identities", [C("PARTY_IDENTITY", "at0018", "Group name", "A name by which the group is known.", [
            A("details", [C("ITEM_TREE", "at0019", "Name details", "The name.", [ITEMS(
                E("at0020", "Name", "The name of the group, as it is displayed.", [DV("DV_TEXT")], occ=(1, 1)))])])],
            occ=(1, STAR), comment="Corresponds to FHIR Group.name.")], card=(1, STAR, False, False)),
        A("contacts", [electronic_contact("at0021", "at0022", "at0023", "at0024")], existence=(0, 1)),
        A("relationships", [SLOT("PARTY_RELATIONSHIP", "at0025", "Relationship",
                                 "The group's membership of an organisation or of another group, such as the organisation that manages it.",
                                 [REL % "party_membership"], occ=(0, STAR),
                                 comment="Corresponds to FHIR Group.managingEntity, where that is an organisation. Members are not listed here: a member records its membership of the group as a relationship of its own.")],
          existence=(0, 1)),
    ])


GROUP = archetype("openEHR-DEMOGRAPHIC-GROUP.group.v1", "8db8d241-5add-4a8a-910f-d0ceb494fbbc", _group, {
    "purpose": "To record a group of parties as a party in a demographic service: its names, identifiers, the kind of members it has, the traits they share and its electronic contacts.",
    "use": "Use for a group that has no legal or administrative standing of its own: a household, a patient cohort, a team that is not a care team, a group of devices. The group's members are not listed in the group: each member records a membership relationship to it, so the group is the target. A group may instead describe its members by the traits they share, without listing any.",
    "misuse": "Not for an organisation or a department with a legal or administrative standing: use an ORGANISATION. Not for a care team: use the care team archetype.",
    "keywords": ["group", "household", "cohort", "team", "members", "demographics"],
    "references": "Aligned with %s. The coded lists are bound to the HL7 code systems they mirror." % fhir("resource Group"),
}, bindings={"group-type": {"at0004": "person", "at0005": "practitioner", "at0006": "device"}})


# ---------------------------------------------------------------- PARTY_RELATIONSHIPs

def _relationship(text, description, details, targets):
    def build():
        return C("PARTY_RELATIONSHIP", "at0000", text, description, [
            A("details", [C("ITEM_TREE", "at0001", "Details", "Data about the relationship.", [ITEMS(*details())])],
              existence=(0, 1)),
            A("target", [PARTY_REF(*targets)]),
        ])
    return build


def _care_details():
    return [
        E("at0002", "Care relationship type", "The part the target plays in the source party's care.",
          [CODED(("at0003", "Primary care provider", "The target is the source party's primary care provider, such as a general practitioner. Corresponds to FHIR Patient.generalPractitioner."),
                 ("at0004", "Responsible care provider", "The target is responsible for the source party's care."),
                 ("at0005", "Care team", "The target is a care team that cares for the source party. Corresponds to FHIR CareTeam.subject."),
                 ("at0006", "Case manager", "The target coordinates the source party's care across providers."),
                 ("at0007", "Managing organisation", "The target is the organisation that manages the source party's care and record. Corresponds to FHIR Patient.managingOrganization.")),
           DV("DV_TEXT")]),
        E("at0008", "Reason", "Why the care relationship exists, such as the condition or the referral it follows.",
          [DV("DV_TEXT")], occ=(0, STAR)),
        E("at0009", "Comment", "A note about the relationship.", [DV("DV_TEXT")]),
    ]


def _membership_details():
    return [
        E("at0002", "Member role", "The part the member plays in the group or organisation.", [DV("DV_TEXT")],
          occ=(0, STAR), comment="Coding is preferred, for example with SNOMED CT. Corresponds to FHIR CareTeam.participant.role and PractitionerRole.code."),
        E("at0003", "Comment", "A note about the membership.", [DV("DV_TEXT")]),
        E("at0004", "Specialty", "A specialty in which the member works in the group or organisation.", [DV("DV_TEXT")],
          occ=(0, STAR), comment="Coding is preferred. Corresponds to FHIR PractitionerRole.specialty."),
        E("at0005", "Preferred", "Whether this is the membership whose role is shown and used by default, where the member holds several.",
          [DV("DV_BOOLEAN")], comment="FHIR R4 has no element for it."),
    ]


def _assignment_details():
    return [
        E("at0002", "Specialty", "The specialty in which the actor holds the role.", [DV("DV_TEXT")], occ=(0, STAR),
          comment="Corresponds to FHIR PractitionerRole.specialty."),
        E("at0003", "Comment", "A note about the assignment.", [DV("DV_TEXT")]),
    ]


def _behalf_details():
    return [
        E("at0002", "Basis", "What the authority to act rests on, such as a contract, a mandate or a legal guardianship.",
          [DV("DV_TEXT")]),
        E("at0003", "Comment", "A note about the relationship.", [DV("DV_TEXT")]),
    ]


_REL_USE = ("The relationship is held by its source party and versioned with it; its time_validity is the period in "
            "which it is active. The archetype id is the relationship's type.")

CARE_RELATIONSHIP = archetype(
    "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.care_relationship.v1", "c6b91a62-edd9-4921-b3da-f8f3a639873a",
    _relationship("Care relationship",
                  "The source party, usually a patient, is in the care of the target party: a care provider, a care team or an organisation.",
                  _care_details, ["PERSON", "GROUP", "ORGANISATION"]), {
        "purpose": "To record that a patient is in the care of a care provider, a care team or an organisation, and in which part.",
        "use": "Use in the patient's party, with the patient as source. " + _REL_USE + " Read from the target, the care relationships are a care provider's or a team's patients.",
        "misuse": "Not for a family or social relationship between persons. Not for a care provider's membership of a team: use a membership.",
        "keywords": ["care relationship", "caseload", "care team", "general practitioner", "patient"],
        "references": "Derived from the provider relationship of the CKM draft openEHR-DEMOGRAPHIC-PERSON.person-patient.v0. Aligned with %s." % fhir("elements Patient.generalPractitioner and Patient.managingOrganization and the resource CareTeam"),
    })

PARTY_MEMBERSHIP = archetype(
    "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.party_membership.v1", "6b5f2560-99b0-43f2-af31-7a22ae17c0f8",
    _relationship("Membership", "The source party is a member of the target party: a group, such as a care team, or an organisation.",
                  _membership_details, ["GROUP", "ORGANISATION"]), {
        "purpose": "To record that a party is a member of a group, such as a care team, or of an organisation, and in which part.",
        "use": "Use in the member's party, with the member as source. " + _REL_USE,
        "misuse": "Not for a patient in the care of a team: use a care relationship. Not for holding a role: use a role assignment.",
        "keywords": ["membership", "member", "care team", "employment", "affiliation"],
        "references": "Derived from the employment relationship of the CKM draft openEHR-DEMOGRAPHIC-ROLE.individual_provider.v0. Aligned with %s." % fhir("elements CareTeam.participant and PractitionerRole.organization"),
    })

ROLE_ASSIGNMENT = archetype(
    "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.role_assignment.v1", "c37cec06-3a25-4b3a-b811-3a7ed9ccdbd4",
    _relationship("Role assignment", "The source actor holds the target role.", _assignment_details, ["ROLE"]), {
        "purpose": "To record that an actor holds a role, such as care provider or patient, for a period.",
        "use": "Use in the actor's party, with the actor as source and a ROLE as target, where a service keeps one ROLE per function and records who holds it. " + _REL_USE,
        "misuse": "Not where each ROLE names its own performer: the ROLE's performer already says who holds it.",
        "keywords": ["role assignment", "role", "function", "practitioner role"],
        "references": "Aligned with %s." % fhir("resource PractitionerRole: its practitioner, code, specialty and period"),
    })

ACTING_ON_BEHALF = archetype(
    "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.acting_on_behalf.v1", "7069d50e-a169-473c-bbb4-023328060063",
    _relationship("Acting on behalf",
                  "The source actor acts on behalf of the target party, such as an agent operated by an organisation, or a person who represents another.",
                  _behalf_details, ["ORGANISATION", "PERSON", "GROUP"]), {
        "purpose": "To record that an actor acts on behalf of another party, and on what authority.",
        "use": "Use in the acting party, with the actor as source: a software agent and the organisation that operates it, a representative and the person represented. " + _REL_USE,
        "misuse": "Not for membership of a group or an organisation: use a membership.",
        "keywords": ["acting on behalf", "agent", "owner", "representative", "mandate", "guardian"],
        "references": "Aligned with %s." % fhir("elements Device.owner and Provenance.agent.onBehalfOf"),
    })

PART_OF = archetype(
    "openEHR-DEMOGRAPHIC-PARTY_RELATIONSHIP.part_of.v1", "3ea6edd4-fa71-4022-ad2e-8c2216d19c6e",
    _relationship("Part of",
                  "The source organisation is a part of the target organisation, such as a ward of a hospital or a subsidiary of a company.",
                  lambda: [E("at0002", "Comment", "A note about the relationship.", [DV("DV_TEXT")])],
                  ["ORGANISATION"]), {
        "purpose": "To record that an organisation is a part of another, such as a department of a hospital, a ward of a department or a subsidiary of a company.",
        "use": "Use in the part's party, with the part as source and the organisation it belongs to as target, so each part names its parent and the hierarchy is read upwards. " + _REL_USE,
        "misuse": "Not for membership of an organisation by a person, a group or an agent: use a membership. Not for a contract or an affiliation between independent organisations: use a membership of a group that stands for the network.",
        "keywords": ["part of", "hierarchy", "department", "subsidiary", "parent organisation"],
        "references": "Derived from the relationship between an organisation and its divisions in the CKM draft openEHR-DEMOGRAPHIC-ORGANISATION.organisation.v0. Aligned with %s." % fhir("element Organization.partOf"),
    })

# ---------------------------------------------------------------- CLUSTERs in a party's details

def _health_insurance():
    return C("CLUSTER", "at0000", "Health insurance",
             "Cover for the cost of a person's care by an insurer or another payer.", [ITEMS(
        E("at0001", "Coverage identifier",
          "Another identifier of the cover, such as a policy or certificate number, or the cover's identifier in another system.",
          [DV("DV_IDENTIFIER")], occ=(0, STAR), comment="Corresponds to FHIR Coverage.identifier."),
        E("at0002", "Insured member number", "The number under which the payer knows the insured person.",
          [DV("DV_IDENTIFIER")],
          comment="Record the kind of number in type (for example HL7 v2 table 0203 code MB, member number) and the payer in issuer. Corresponds to FHIR Coverage.identifier of type MB, and also to Coverage.subscriberId where the insured person is the subscriber."),
        E("at0003", "Insurance type", "The kind of cover, such as basic or supplementary health insurance.",
          [DV("DV_TEXT")], comment="Coding is preferred. Corresponds to FHIR Coverage.type."),
        E("at0004", "Last verified", "When the cover was last checked with the payer or a register.",
          [DV("DV_DATE_TIME")],
          comment="FHIR R4 Coverage has no element for it; a CoverageEligibilityResponse records such a check."),
        E("at0005", "Plan", "The plan or policy within the kind of cover, such as a named package.",
          [DV("DV_TEXT")],
          comment="Coding is preferred. Corresponds to FHIR Coverage.class of type plan: its value and name."),
        E("at0006", "Period of cover", "The period in which the cover holds.", [DV("DV_INTERVAL<DV_DATE>")],
          comment="Whether the cover is current follows from the period. Corresponds to FHIR Coverage.period."),
        E("at0007", "Payer identifier", "An identifier of the insurer or other payer.", [DV("DV_IDENTIFIER")],
          comment="Record the scheme, such as a national register of insurers, in type and the register in issuer. A reader finds the payer's ORGANISATION party by the same identifier. Corresponds to FHIR Coverage.payor."),
        E("at0008", "Payer name", "The name of the insurer or other payer.", [DV("DV_TEXT")],
          comment="Corresponds to the display of FHIR Coverage.payor."),
        E("at0009", "Comment", "A note about the cover.", [DV("DV_TEXT")]))])


HEALTH_INSURANCE = archetype("openEHR-DEMOGRAPHIC-CLUSTER.health_insurance.v1", "a7e25375-3f80-4253-8d63-6dad08b2ac50",
                             _health_insurance, {
    "purpose": "To record a person's cover for the cost of care: who pays, under which number and plan, and for which period.",
    "use": "Use in the details of a patient's party, one cluster for each cover. The payer may be an insurer or another payer, such as a public body that pays for a person's care under a payment agreement or by where the person lives: record its identifier and name as the payer's, and the period it pays for as the period of cover. Record the last check of the cover with the payer or a register as the last verified time.",
    "misuse": "Not for claims or invoices. Not for the payer's own details: they belong to the payer's ORGANISATION party. Not for an image or a scan of an insurance card.",
    "keywords": ["health insurance", "coverage", "insurer", "payer", "policy", "member number"],
    "references": "Aligned with %s. Identifier types from HL7 v2 table 0203." % fhir("resource Coverage"),
})


def _identity_document():
    return C("CLUSTER", "at0000", "Identity document",
             "A document that establishes a person's identity, such as a passport or an identity card, as it was presented and checked.", [ITEMS(
        E("at0001", "Document identifier", "The number of the document.", [DV("DV_IDENTIFIER")],
          comment="Record the issuing country or authority in issuer, and the document's HL7 v2 table 0203 code, where it has one, in type. FHIR R4 records it as a Patient.identifier of that type."),
        E("at0002", "Document type", "The kind of document.", [CODED(
            ("at0010", "Passport", "A passport. HL7 v2 table 0203 code PPN."),
            ("at0011", "National identity card", "An identity card that a state issues to its citizens or residents."),
            ("at0012", "Driving licence", "A driving licence. HL7 v2 table 0203 code DL."),
            ("at0013", "Residence permit", "A document that permits a foreign national to reside in a country."),
            ("at0014", "Other", "Another document that establishes a person's identity.")),
            DV("DV_TEXT")]),
        E("at0003", "Valid until", "The last date on which the document is valid.", [DV("DV_DATE")]),
        E("at0004", "Register checked at", "When the document was checked against a register of lost and stolen documents.",
          [DV("DV_DATE_TIME")]),
        E("at0005", "Register check result", "What the check against a register of lost and stolen documents found.", [CODED(
            ("at0015", "Not reported", "The register does not report the document as lost or stolen."),
            ("at0016", "Reported lost or stolen", "The register reports the document as lost or stolen."),
            ("at0017", "Unknown", "The register gave no answer about the document.")),
            DV("DV_TEXT")]),
        E("at0007", "Comment", "A note about the document or its check.", [DV("DV_TEXT")]),
        E("at0008", "Verified by", "An identifier of the person who saw the document and established the person's identity from it, such as a care provider's registration number.",
          [DV("DV_IDENTIFIER")]),
        E("at0009", "Verified at", "When a member of staff saw the document and established the person's identity from it.",
          [DV("DV_DATE_TIME")]))])


IDENTITY_DOCUMENT = archetype("openEHR-DEMOGRAPHIC-CLUSTER.identity_document.v1", "fc2d354b-e731-414a-ba1b-0e02bb12924c",
                              _identity_document, {
    "purpose": "To record a document that establishes a person's identity, such as a passport, an identity card or a driving licence: its kind, number and validity, a check against a register of lost and stolen documents, and who established the identity from it and when.",
    "use": "Use in the details of a patient's party, one cluster for each document. Where a service must establish a patient's identity from a document before it provides care, the verifier and the verified time record that it did.",
    "misuse": "Not for an image or a scan of the document: record its data only. Not for the person's other identifiers, such as a national person number: record those as the person's identifiers.",
    "keywords": ["identity document", "passport", "identity card", "driving licence", "residence permit", "identification"],
    "references": "The document types are bound to HL7 v2 table 0203 where it has a code for them (PPN, DL). FHIR R4 has no resource for an identity document: its number corresponds to an identifier of that type, as in %s." % fhir("element Patient.identifier"),
}, bindings={"v2-0203": {"at0010": "PPN", "at0012": "DL"}})

def _scheduling():
    return C("CLUSTER", "at0000", "Scheduling", "Whether and how a resource can be planned.", [ITEMS(
        E("at0001", "Plannable", "Whether the resource can be planned.", [DV("DV_BOOLEAN")],
          comment="Corresponds to FHIR Schedule.active."),
        E("at0002", "Capacity", "How many appointments or stays the resource takes at one time.", [DV("DV_COUNT")],
          comment="FHIR R4 Schedule has no element for it."),
        E("at0003", "Location", "For a device or another resource that is moved about: the code of the location it is in, as that location's code records it.",
          [DV("DV_IDENTIFIER")], comment="Corresponds to FHIR Device.location."),
        E("at0004", "Comment", "A note about planning the resource.", [DV("DV_TEXT")],
          comment="Corresponds to FHIR Schedule.comment."))])


SCHEDULING = archetype("openEHR-DEMOGRAPHIC-CLUSTER.scheduling.v1", "24f4af2e-09e0-477d-9041-79b1a8390480", _scheduling, {
    "purpose": "To record whether and how a resource can be planned: a location, a device or a unit of an organisation.",
    "use": "Use in the details of the party or the location that is the resource, one cluster for it: the resource is what the cluster sits on, as FHIR Schedule.actor names it. A device that stands in a room or at a bed records that location's code.",
    "misuse": "Not for appointments, slots or opening hours: they belong to a scheduling service. Not for a person's availability.",
    "keywords": ["scheduling", "planning", "capacity", "resource", "appointment"],
    "references": "Aligned with %s." % fhir("resources Schedule and Device"),
})


def _location():
    return C("CLUSTER", "at0000", "Location",
             "A place where care takes place, such as a ward, a room or a bed.", [ITEMS(
        E("at0001", "Location code", "A code that identifies the location within the organisation that manages it.",
          [DV("DV_IDENTIFIER")], comment="Corresponds to FHIR Location.identifier."),
        E("at0007", "Name", "The name of the location, as people use it.", [DV("DV_TEXT")],
          comment="Corresponds to FHIR Location.name."),
        E("at0008", "Physical type", "The kind of place.", [CODED(
            ("at0011", "Site", "A collection of buildings or other locations, such as a site or a campus. FHIR location-physical-type code si."),
            ("at0012", "Building", "Any building or structure, which may contain rooms, corridors and wings. FHIR location-physical-type code bu."),
            ("at0013", "Wing", "A wing within a building, which often contains levels, rooms and corridors. FHIR location-physical-type code wi."),
            ("at0014", "Ward", "A section of a medical facility that may contain rooms and other kinds of location. FHIR location-physical-type code wa."),
            ("at0015", "Level", "A level in a building or structure of several levels. FHIR location-physical-type code lvl."),
            ("at0016", "Corridor", "A corridor within a building, which may connect rooms. FHIR location-physical-type code co."),
            ("at0017", "Room", "A space allocated as a room, with or without walls and a roof. FHIR location-physical-type code ro."),
            ("at0018", "Bed", "A space allocated for sleeping or lying on: not the bed or trolley that may be moved about, but the space it occupies. FHIR location-physical-type code bd."),
            ("at0019", "Vehicle", "A means of transport. FHIR location-physical-type code ve."),
            ("at0020", "House", "A dwelling, usually where a person or a patient lives. FHIR location-physical-type code ho."),
            ("at0021", "Cabinet", "A container that stores goods, equipment, medications or other items. FHIR location-physical-type code ca."),
            ("at0022", "Road", "A named path between two points. FHIR location-physical-type code rd."),
            ("at0023", "Area", "A defined physical boundary, such as a flood risk zone, a region or a postcode. FHIR location-physical-type code area."),
            ("at0024", "Jurisdiction", "A wide scope that covers a conceptual domain, such as a nation, a province or state, or a business, not only a physical boundary. FHIR location-physical-type code jdn.")),
            DV("DV_TEXT")],
          comment="The codes match the FHIR R4 location-physical-type code system one to one. Corresponds to FHIR Location.physicalType."),
        E("at0003", "Status", "Whether the location is in use.", [CODED(
            ("at0004", "Active", "The location is operational. FHIR LocationStatus code active."),
            ("at0005", "Suspended", "The location is temporarily closed. FHIR LocationStatus code suspended."),
            ("at0006", "Inactive", "The location is no longer used. FHIR LocationStatus code inactive."))],
          comment="The codes match FHIR LocationStatus. Corresponds to FHIR Location.status."),
        E("at0002", "Blocked period", "A period in which the location may not be used, such as for maintenance.",
          [DV("DV_INTERVAL<DV_DATE>")], occ=(0, STAR),
          comment="FHIR R4 has no element for it. Whether the location is occupied is not recorded here: it follows from admissions."),
        E("at0025", "Default characteristic",
          "A characteristic that a stay in the location has unless stated otherwise, such as a level of care or of security.",
          [DV("DV_TEXT")], occ=(0, STAR), comment="Coding is preferred. FHIR R4 has no element for it."),
        E("at0009", "Comment", "A note about the location.", [DV("DV_TEXT")],
          comment="Corresponds to FHIR Location.description."),
        SLOT("CLUSTER", "at0010", "Sub-location", "A location within this one, such as a bed in a room.",
             [LOCAL_SLOT("location")], occ=(0, STAR),
             comment="Corresponds to FHIR Location.partOf, read from the part."),
        SLOT("CLUSTER", "at0026", "Scheduling", "Whether and how the location can be planned.",
             [LOCAL_SLOT("scheduling")]))])


LOCATION = archetype("openEHR-DEMOGRAPHIC-CLUSTER.location.v1", "cde57a90-ba97-4db2-854c-21c2ea23c47f", _location, {
    "purpose": "To record a place where care takes place, such as a ward, a room or a bed: its code, name, kind and status, the periods in which it may not be used, the places within it and how it can be planned.",
    "use": "Use in the details of the ORGANISATION that manages the place, one cluster for each place. A location holds the places within it as sub-locations, such as a room its beds.",
    "misuse": "Not for a site, a building or a wing with an identity of its own, such as its own identifiers or contacts: that is an ORGANISATION, linked to the one it belongs to by a part of relationship. Not for a person's address: use an address. Not for whether a place is occupied: that follows from admissions.",
    "keywords": ["location", "ward", "room", "bed", "facility"],
    "references": "Aligned with %s. The physical types and statuses are bound to the FHIR code systems location-physical-type and location-status." % fhir("resource Location"),
}, bindings={
    "location-physical-type": {"at0011": "si", "at0012": "bu", "at0013": "wi", "at0014": "wa", "at0015": "lvl",
                               "at0016": "co", "at0017": "ro", "at0018": "bd", "at0019": "ve", "at0020": "ho",
                               "at0021": "ca", "at0022": "rd", "at0023": "area", "at0024": "jdn"},
    "location-status": {"at0004": "active", "at0005": "suspended", "at0006": "inactive"},
})

def _annotations():
    return C("CLUSTER", "at0000", "Annotations",
             "Short annotations about a party, each kept under a key that a deployment chooses.", [ITEMS(
        E("at0001", "Annotation", "One annotation: its name is its key, its value the annotation.",
          [DV("DV_TEXT")], occ=(0, STAR),
          comment="The ELEMENT's name is the key, and a deployment chooses its keys; a query names one as items[at0001, 'key']. FHIR R4 has no core element for such values: it records them as extensions."))])


ANNOTATIONS = archetype("openEHR-DEMOGRAPHIC-CLUSTER.annotations.v1", "ae64602d-8ebf-429d-93a6-128af162e751", _annotations, {
    "purpose": "To record short annotations about a party, each under a key that a deployment chooses, such as a code another system uses for the party or a note for planning.",
    "use": "Use in the details of an organisation, an agent or a group, one cluster for the party, with one Annotation element for each key. The element's name is the key: keep each key's meaning in the deployment's documentation. Settings for how a party is displayed, such as a colour, may instead be kept as item tags, where the service supports them.",
    "misuse": "Not for an identifying value, such as a person's name or a national number: it would escape the masking a service applies to identifying elements. Not for anything another archetype or node holds, such as an identifier, an address or a scheduling detail. Not for clinical content.",
    "keywords": ["annotation", "note", "label", "key", "extension"],
    "references": "FHIR R4 (4.0.1) has no core element for such values: it records them as extensions (https://hl7.org/fhir/R4/extensibility.html).",
})

# ---------------------------------------------------------------- credits

# Cadasto authors these archetypes. Code24's demographic archetypes were used in writing each
# of them, so each names Code24 as another contributor and says in its references what it took.
# The openEHR CKM drafts and the Dutch zibs they are aligned with are acknowledged in the
# references only: neither the openEHR Foundation nor Nictiz took part in writing them.
CODE24 = "Code24, the Netherlands"


def zibs(names):
    return "Aligned with the zibs %s (Nictiz, https://zibs.nl)." % names


CREDITS = {
    PERSON: ("Inspired by Code24's PERSON.person.v2, PARTY_IDENTITY.person_name.v2 and ADDRESS.address.v2, "
             "with their national name parts and house number parts. "
             + zibs("Patient, NameInformation, AddressInformation, ContactInformation, ContactPerson, "
                    "MaritalStatus, Nationality and LifeStance")),
    ROLE: "Inspired by Code24's ROLE.Role.v1.",
    AGENT: "Inspired by Code24's AGENT.Agent.v1.",
    CARE_TEAM: "Inspired by Code24's GROUP.Group.v2, which it uses for care teams.",
    ORGANISATION: ("Inspired by Code24's ORGANISATION.organisation.v2 and GROUP.Structure.v1. "
                   + zibs("HealthcareProvider")),
    GROUP: "Inspired by Code24's GROUP.Group.v2.",
    CARE_RELATIONSHIP: ("Inspired by the relationships of Code24's demographic model that put a patient in a "
                        "care team's or a care provider's care."),
    PARTY_MEMBERSHIP: "Inspired by the membership relationship and the function of Code24's demographic model.",
    ROLE_ASSIGNMENT: "Inspired by the role relationship of Code24's demographic model.",
    PART_OF: "Inspired by the structure relationship of Code24's demographic model.",
    HEALTH_INSURANCE: ("Inspired by Code24's CLUSTER.person_identifier_insurance.v2, whose at-codes it keeps, "
                       "and ADDRESS.residence_principle.v2. " + zibs("Payer")),
    IDENTITY_DOCUMENT: ("Inspired by Code24's CLUSTER.person_identifier_wid.v2, whose at-codes it keeps; at0006, "
                        "its image of the document, is left unused."),
    SCHEDULING: "Inspired by Code24's GROUP.Resource.v1.",
    LOCATION: ("Inspired by Code24's CLUSTER.room.v1 and GROUP.Structure.v1; where a concept is the same, it "
               "keeps room.v1's at-codes."),
    ANNOTATIONS: "Adapted from Code24's CLUSTER.annotations.v1.",
}
for _arch, _what in CREDITS.items():
    _arch.description["contributors"] = [CODE24]
    _arch.description["references"] = "%s %s" % (_arch.description["references"], _what)


LOCAL = [EHR_STATUS, FOLDER, PERSON, ROLE, AGENT, CARE_TEAM, ORGANISATION, GROUP,
         CARE_RELATIONSHIP, PARTY_MEMBERSHIP, ROLE_ASSIGNMENT, ACTING_ON_BEHALF, PART_OF,
         HEALTH_INSURANCE, IDENTITY_DOCUMENT, SCHEDULING, LOCATION, ANNOTATIONS]


# ---------------------------------------------------------------- translations

# The languages every local archetype is translated into besides its original English. Each
# has a file, translations/<language>.json, that maps an archetype id to its description
# (purpose, use, misuse, keywords) and its terms (at-code -> text, description, comment).
LANGUAGES = ("nl",)
TRANSLATIONS = pathlib.Path(__file__).resolve().parent / "translations"


def load_translations():
    """Attach each language's translation to every local archetype, and refuse one that
    misses an archetype, a description field or a term, or adds one English lacks."""
    for lang in LANGUAGES:
        data = json.loads((TRANSLATIONS / ("%s.json" % lang)).read_text(encoding="utf-8"))
        ids = {a.archetype_id for a in LOCAL}
        for extra in sorted(set(data) - ids):
            raise ValueError("%s.json translates %s, which is not a local archetype" % (lang, extra))
        for arch in LOCAL:
            if arch.archetype_id not in data:
                raise ValueError("%s.json has no translation of %s" % (lang, arch.archetype_id))
            tr = data[arch.archetype_id]
            desc = tr["description"]
            for key in ("purpose", "use", "misuse", "keywords"):
                if not desc.get(key):
                    raise ValueError("%s.json: %s has no %s" % (lang, arch.archetype_id, key))
            terms = {}
            for code, (text, description, comment) in arch.terms.items():
                t = tr["terms"].get(code)
                if t is None or not t.get("text") or not t.get("description"):
                    raise ValueError("%s.json: %s has no %s" % (lang, arch.archetype_id, code))
                if bool(comment) != bool(t.get("comment")):
                    raise ValueError("%s.json: %s %s has a comment on one side only"
                                     % (lang, arch.archetype_id, code))
                terms[code] = (t["text"], t["description"], t.get("comment"))
            for extra in sorted(set(tr["terms"]) - set(arch.terms)):
                raise ValueError("%s.json: %s has no term %s in English" % (lang, arch.archetype_id, extra))
            arch.translations[lang] = {"description": desc, "terms": terms}


# ---------------------------------------------------------------- templates

def _fill_name(t, base):
    fill(t, base + "/details[at0039]/items[at0041]", CKM["structured_name"])


def _fill_contacts(t, base="/contacts[at0046]", postal=("at0052", "at0053", "at0054"),
                   electronic=("at0055", "at0056", "at0057")):
    fill(t, base + "/addresses[%s]/details[%s]/items[%s]" % postal, CKM["address"])
    fill(t, base + "/addresses[%s]/details[%s]/items[%s]" % electronic, CKM["electronic_communication"])


def _fill_contact_person(t, slot):
    fill(t, slot, CKM["person"])
    cp = slot.rsplit("[", 1)[0] + "[openEHR-EHR-CLUSTER.person.v1]/items"
    fill(t, cp + "[at0002]", CKM["structured_name"])
    fill(t, cp + "[at0005]", CKM["address"])
    fill(t, cp + "[at0006]", CKM["electronic_communication"])


def _fill_electronic(t, contact, address, tree, slot):
    fill(t, "/contacts[%s]/addresses[%s]/details[%s]/items[%s]" % (contact, address, tree, slot),
         CKM["electronic_communication"])


def ehr_status():
    t = instantiate(EHR_STATUS)
    keep_open(t, "/other_details[at0002]")
    return t


def folder():
    t = instantiate(FOLDER)
    keep_open(t, "/details[at0002]")
    return t


def patient():
    t = instantiate(PERSON)
    d = "/details[at0001]/items"
    existence(t, "/", "details", 1, 1)
    occurrences(t, d + "[at0002]", 1, STAR)
    drop(t, d + "[at0024]")
    fill(t, d + "[at0023]", CKM["address"])
    fill(t, d + "[at0030]", HEALTH_INSURANCE, IDENTITY_DOCUMENT)
    _fill_contact_person(t, d + "[at0029]")
    _fill_name(t, "/identities[at0031]")
    occurrences(t, "/identities[at0043]", 0, 1)
    _fill_contacts(t)
    fill(t, "/relationships[at0058]", CARE_RELATIONSHIP, ROLE_ASSIGNMENT)
    return t


def care_provider():
    t = instantiate(PERSON)
    d = "/details[at0001]/items"
    drop(t, d + "[at0009]", d + "[at0010]", d + "[at0011]", d + "[at0022]", d + "[at0023]",
         d + "[at0029]", d + "[at0030]", d + "[at0059]", d + "[at0060]")
    drop(t, "/identities[at0043]")
    occurrences(t, "/identities[at0031]", 1, STAR)
    _fill_name(t, "/identities[at0031]")
    _fill_contacts(t)
    fill(t, "/relationships[at0058]", PARTY_MEMBERSHIP, ROLE_ASSIGNMENT)
    return t


def role():
    t = instantiate(ROLE)
    drop(t, "/details[at0001]/items[at0007]")
    _fill_electronic(t, "at0016", "at0017", "at0018", "at0019")
    existence(t, "/", "relationships", 0, 0)
    return t


def agent():
    t = instantiate(AGENT)
    d = "/details[at0001]/items"
    fill(t, d + "[at0017]", SCHEDULING, ANNOTATIONS)
    occurrences(t, d + "[%s]" % SCHEDULING.archetype_id, 0, 1)
    occurrences(t, d + "[%s]" % ANNOTATIONS.archetype_id, 0, 1)
    fill(t, d + "[at0016]", CKM["device"])
    _fill_electronic(t, "at0025", "at0026", "at0027", "at0028")
    fill(t, "/relationships[at0029]", ACTING_ON_BEHALF, PARTY_MEMBERSHIP, ROLE_ASSIGNMENT)
    return t


def care_team():
    t = instantiate(CARE_TEAM)
    drop(t, "/details[at0001]/items[at0021]")
    _fill_electronic(t, "at0025", "at0026", "at0027", "at0028")
    existence(t, "/", "relationships", 0, 0)
    return t


def organisation():
    t = instantiate(ORGANISATION)
    d = "/details[at0001]/items"
    fill(t, d + "[at0019]", LOCATION, SCHEDULING, ANNOTATIONS)
    occurrences(t, d + "[%s]" % SCHEDULING.archetype_id, 0, 1)
    occurrences(t, d + "[%s]" % ANNOTATIONS.archetype_id, 0, 1)
    room = d + "[%s]/items" % LOCATION.archetype_id
    fill(t, room + "[at0010]", LOCATION)
    fill(t, room + "[at0026]", SCHEDULING)
    bed = room + "[%s]/items" % LOCATION.archetype_id
    drop(t, bed + "[at0010]")
    fill(t, bed + "[at0026]", SCHEDULING)
    _fill_contact_person(t, d + "[at0018]")
    _fill_contacts(t, "/contacts[at0031]", ("at0036", "at0037", "at0038"), ("at0039", "at0040", "at0041"))
    fill(t, "/relationships[at0042]", PART_OF, PARTY_MEMBERSHIP, ROLE_ASSIGNMENT)
    return t


def group():
    t = instantiate(GROUP)
    fill(t, "/details[at0001]/items[at0017]", ANNOTATIONS)
    occurrences(t, "/details[at0001]/items[%s]" % ANNOTATIONS.archetype_id, 0, 1)
    _fill_electronic(t, "at0021", "at0022", "at0023", "at0024")
    existence(t, "/", "relationships", 0, 0)
    return t


# The elements of the CKM address cluster that locate an address on a map: geolocation code,
# latitude, longitude, altitude and map URL.
_GEOLOCATION = ("at0021", "at0007", "at0008", "at0009", "at0019")
# The address cluster's Use, which the CONTACT that holds the address already names.
_ADDRESS_USE = ("at0014",)
# The elements a place of birth keeps: city or town, and country.
_BIRTHPLACE = ("at0002", "at0006")


def _addresses(node, acc=None):
    """Every root of the CKM address cluster below node, at any depth."""
    acc = [] if acc is None else acc
    for a in node.attrs:
        for c in a.children:
            if c.kind == "root" and c.archetype is CKM["address"]:
                acc.append(c)
            if c.kind in ("complex", "root"):
                _addresses(c, acc)
    return acc


def _drop_items(node, codes):
    drop(node, *["/items[%s]" % code for code in codes])


def _trim_addresses(t):
    """Drop the geolocation elements and the use from every address of the template."""
    found = _addresses(t)
    if not found:
        raise KeyError("no address cluster to trim")
    for address in found:
        _drop_items(address, _GEOLOCATION + _ADDRESS_USE)
    return t


# The street name, house number, house number letter and house number addition beside the
# address cluster of a postal address, by template: the contact, its ADDRESS, the ADDRESS's
# ITEM_TREE and the four elements' codes.
_PERSON_POSTAL = ("at0046", "at0052", "at0053", ("at0072", "at0073", "at0074", "at0075"))
_ORGANISATION_POSTAL = ("at0031", "at0036", "at0037", ("at0043", "at0044", "at0045", "at0046"))


def _no_street_parts(t, postal):
    """Drop the street and house number parts of a postal address, which keeps its address
    cluster: the street is written in the cluster's address line."""
    contact, address, tree, parts = postal
    items = "/contacts[%s]/addresses[%s]/details[%s]/items" % (contact, address, tree)
    drop(t, *["%s[%s]" % (items, code) for code in parts])
    find(t, "%s[%s]" % (items, CKM["address"].archetype_id))


def patient_v2():
    """The patient with no pseudonym, no religion or belief, no contact persons, no
    geolocation or use in any address, and a place of birth that holds its city or town and
    its country only."""
    t = patient()
    d = "/details[at0001]/items"
    drop(t, "/identities[at0043]")
    drop(t, d + "[at0060]", d + "[%s]" % CKM["person"].archetype_id)
    _no_street_parts(t, _PERSON_POSTAL)
    birthplace = find(t, d + "[%s]" % CKM["address"].archetype_id)
    # The geolocation elements and the use go with every other address's, in _trim_addresses.
    _drop_items(birthplace, [c.node_id for c in birthplace.attr("items").children if c.kind == "complex"
                             and c.node_id not in _BIRTHPLACE + _GEOLOCATION + _ADDRESS_USE])
    return _trim_addresses(t)


def care_provider_v2():
    """The care provider with no date of birth, and no geolocation or use in any address."""
    t = care_provider()
    drop(t, "/details[at0001]/items[at0003]")
    _no_street_parts(t, _PERSON_POSTAL)
    return _trim_addresses(t)


def organisation_v2():
    """The organisation with no contact persons, no scheduling and no geolocation or use in any
    address. The scheduling clusters v1 fills its slots with, for the organisation, its rooms
    and their beds, are taken out, so those slots stay unfilled and closed."""
    t = organisation()
    d = "/details[at0001]/items"
    room = d + "[%s]/items" % LOCATION.archetype_id
    bed = room + "[%s]/items" % LOCATION.archetype_id
    drop(t, d + "[%s]" % CKM["person"].archetype_id)
    _no_street_parts(t, _ORGANISATION_POSTAL)
    for where in (d, room, bed):
        drop(t, where + "[%s]" % SCHEDULING.archetype_id)
    return _trim_addresses(t)


CKM = {}  # name -> Archetype, loaded by the build

_PATIENT = {
    "purpose": "A patient as a party, the one an EHR_STATUS subject references: identifiers, at least one, such as the patient number; names, with their national parts, and a pseudonym; date of birth, administrative gender, death, marital status, multiple birth, place of birth, nationality and religion or belief; addresses, telecom, languages and contact persons; health insurance cover and identity documents; and the patient's relationships to care providers, care teams, organisations and roles.",
    "use": "Use for the one party that stands for a patient. The identifier is mandatory: the patient number (DV_IDENTIFIER type MR) and any others, such as a national person number. Names are PARTY_IDENTITYs; a pseudonym is one more, optional. The additional details hold the patient's health insurance cover and identity documents, one cluster each, and no other cluster. Every element leaves its value optional and accepts any null flavour, so a service that keeps identifying values apart can store the party with each of them emptied and flagged masked (openehr code 272), and the party keeps its identities. Contact persons such as next of kin are recorded inline, as FHIR Patient.contact does. A care relationship to a care provider, a care team or an organisation puts the patient in their care; a role assignment gives the patient a shared role.",
    "misuse": "Not for qualifications or memberships of care teams and organisations: a patient who is also a care provider has a care provider party as well, of template openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1. Not for clinical observations about the patient. Not for a photo of the patient or an image of a document.",
    "keywords": ["patient", "person", "name", "pseudonym", "identifier", "address", "contact person", "EHR subject", "care relationship"],
}

_CARE_PROVIDER = {
    "purpose": "A care provider as a party: the person's names, identifiers such as professional registration numbers, administrative gender, qualifications, work contacts and languages, with memberships of care teams and organisations and the roles the person holds.",
    "use": "Use for a member of staff who provides care, such as a physician, a nurse or a therapist. A membership puts the person in a care team or an organisation; a role assignment gives the person a shared function role. Patients reach the person through their own care relationships.",
    "misuse": "Not for the patient side of a care provider who is also a patient: that is a separate patient party, of template openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.",
    "keywords": ["care provider", "practitioner", "healthcare professional", "staff", "qualification"],
}

_ORGANISATION = {
    "purpose": "An organisation: its names by kind, identifiers, types, whether it is active, a description, contact persons, the places where it provides care and how it can be planned, annotations, postal and electronic contacts, and the organisation it is part of, the groups and organisations it is a member of and the roles it holds.",
    "use": "Use for a hospital, a practice, a department, a ward, a laboratory, an insurer or another organisation with a legal or administrative standing. Its locations are the places it manages, such as its rooms, each with the beds within it; a bed holds no further location. A part names the organisation it is part of through a part of relationship of its own; a care provider, a group or an agent records its membership of the organisation in its own party, and a patient a care relationship to it.",
    "misuse": "Not for a care team, a household or another group without a legal or administrative standing: use the template openEHR-DEMOGRAPHIC-GROUP.t_care_team.v1 or openEHR-DEMOGRAPHIC-GROUP.t_group.v1.",
    "keywords": ["organisation", "healthcare provider", "hospital", "department", "practice"],
}

_NO_GEOLOCATION = (" An address holds no geolocation: the geolocation code, latitude, longitude, altitude "
                   "and map URL of its address cluster are left out.")
_NO_ADDRESS_USE = " An address cluster holds no use: a contact's addresses take the use the contact is named by."
_NO_STREET_PARTS = (" A postal address holds its address cluster only, with no street name, house number, "
                    "house number letter or house number addition beside it: the street is written in the "
                    "cluster's address line.")


def _v2(meta, use, replace=(), misuse="", keywords_out=()):
    """The description of a template's v2: its v1's, with the text use added to its use, each
    (field, old, new) of replace made, the text misuse added to its misuse, and the keywords
    keywords_out taken out."""
    d = dict(meta)
    for field, old, new in replace:
        if d[field].count(old) != 1:
            raise ValueError("%s does not name %r once" % (field, old))
        d[field] = d[field].replace(old, new)
    d["use"] += use
    d["misuse"] += misuse
    for k in keywords_out:
        if k not in d["keywords"]:
            raise ValueError("no keyword %r" % k)
    d["keywords"] = [k for k in d["keywords"] if k not in keywords_out]
    return d


TEMPLATES = [
    ("openEHR-EHR-EHR_STATUS.t_ehr_status.v1.0.0", "70c19cf1-96fe-40ea-ae17-e7effd31896b", "EHR status", ehr_status, {
        "purpose": "An EHR status: the archetype id openEHR-EHR-EHR_STATUS.generic.v1, which CDRs give an EHR_STATUS by default, with any ITEM_TREE as its other details, plain or defined by an archetype.",
        "use": "Install it on a CDR whose EHRs carry a default EHR_STATUS, to build a default one, and to validate an EHR_STATUS that names it.",
        "misuse": "Not where the other details must follow one structure: use a template that constrains them.",
        "keywords": ["EHR status", "default"],
    }),
    ("openEHR-EHR-FOLDER.t_folder.v1.0.0", "be12920b-8f93-4839-a0aa-2d1efbb23035", "Folder", folder, {
        "purpose": "A folder: the archetype id openEHR-EHR-FOLDER.generic.v1, with any ITEM_TREE as its details, plain or defined by an archetype, and any sub-folders and items.",
        "use": "Install it on a CDR whose EHRs carry folders with no structure of their own, to build a default folder, and to validate a FOLDER that names it.",
        "misuse": "Not where a folder's details must follow one structure, or its sub-folders or items have a structure of their own: use a template that constrains them.",
        "keywords": ["folder", "directory", "default"],
    }),
    ("openEHR-DEMOGRAPHIC-PERSON.t_patient.v1.0.0", "1c86b6b3-ea97-4c33-9846-c38f16085e54", "Patient", patient, _PATIENT),
    ("openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v1.0.0", "b842cd17-68ca-4c45-b7ba-8357e9c9ff36", "Care provider", care_provider, _CARE_PROVIDER),
    ("openEHR-DEMOGRAPHIC-PERSON.t_patient.v2.0.0", "8af0d0ab-f2c7-4c59-a2db-26b10515fe82", "Patient", patient_v2,
     _v2(_PATIENT, _NO_GEOLOCATION + _NO_ADDRESS_USE + _NO_STREET_PARTS
         + " The place of birth holds its city or town and its country, and nothing else.",
         [("purpose", "names, with their national parts, and a pseudonym;", "names, with their national parts;"),
          ("purpose", "nationality and religion or belief;", "nationality;"),
          ("use", " Names are PARTY_IDENTITYs; a pseudonym is one more, optional.",
           " Names are PARTY_IDENTITYs, at least one; there is no pseudonym identity: record a pseudonym as an "
           "identifier, for example of HL7 v2-0203 type ANON."),
          ("purpose", "addresses, telecom, languages and contact persons;", "addresses, telecom and languages;"),
          ("use", " Contact persons such as next of kin are recorded inline, as FHIR Patient.contact does.", ""),
          ("misuse", "t_care_provider.v1", "t_care_provider.v2")],
         misuse=" Not for contact persons, such as next of kin, family members or an emergency contact: the template holds none.",
         keywords_out=["contact person", "pseudonym"])),
    ("openEHR-DEMOGRAPHIC-PERSON.t_care_provider.v2.0.0", "73338af9-bc37-4ca4-be00-048239f3a8f0", "Care provider", care_provider_v2,
     _v2(_CARE_PROVIDER, _NO_GEOLOCATION + _NO_ADDRESS_USE + _NO_STREET_PARTS + " The template holds no date of birth.", [("misuse", "t_patient.v1", "t_patient.v2")])),
    ("openEHR-DEMOGRAPHIC-ROLE.t_role.v1.0.0", "6f1cec4f-ae23-4636-a0a6-283e9b34178d", "Role", role, {
        "purpose": "A function that actors perform, such as care provider, patient or administrator, with its capabilities and its contacts.",
        "use": "Use for a role in a demographic service. Where a service keeps one ROLE per function, actors hold it through a role assignment relationship of their own; the ROLE then holds no relationships.",
        "misuse": "Not for a person's qualifications or registrations: record those on the person.",
        "keywords": ["role", "function", "capability", "permission"],
    }),
    ("openEHR-DEMOGRAPHIC-AGENT.t_agent.v1.0.0", "a1fe284d-d6aa-4819-9094-f3d66f94b243", "Agent", agent, {
        "purpose": "A non-human actor, such as a software application, a device or a service, with its identifiers, type, maker, versions, status, electronic contacts, how it can be planned, annotations and the parties it acts for.",
        "use": "Use for an application, a device or a service that acts in its own name. A device that is planned, such as one booked for an examination, records that in its scheduling cluster, with the code of the location it stands in. An acting on behalf relationship names the organisation or person it acts for; a membership or a role assignment places it in a group, an organisation or a role.",
        "misuse": "Not for a person who uses an application or a device.",
        "keywords": ["agent", "software", "application", "device", "service"],
    }),
    ("openEHR-DEMOGRAPHIC-GROUP.t_care_team.v1.0.0", "b0e966ee-fe40-4d8e-9421-f9895ea7a2cb", "Care team", care_team, {
        "purpose": "A care team: its names, identifiers, status, categories, period, reasons and electronic contacts.",
        "use": "Use for a care team as a party. The team holds no relationships: members record a membership of the team, and patients a care relationship to it, in their own parties.",
        "misuse": "Not for an organisation or a department with a legal or administrative standing.",
        "keywords": ["care team", "team", "group"],
    }),
    ("openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1.0.0", "3f7d3fce-724b-4587-b4cf-2ee2b9b5e932", "Organisation", organisation, _ORGANISATION),
    ("openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v2.0.0", "1450b36b-d7e0-475f-90d3-d5d7cac75b84", "Organisation", organisation_v2,
     _v2(_ORGANISATION, _NO_GEOLOCATION + _NO_ADDRESS_USE + _NO_STREET_PARTS,
         [("purpose", "a description, contact persons, the places", "a description, the places"),
          ("purpose", "the places where it provides care and how it can be planned,", "the places where it provides care,")],
         misuse=" Not for contact persons of the organisation: the template holds none. A member of staff records a membership of the organisation in its own party.")),
    ("openEHR-DEMOGRAPHIC-GROUP.t_group.v1.0.0", "27bf0e9d-d46f-466b-afd0-aa2962eb3f4f", "Group", group, {
        "purpose": "A group of parties: its names, identifiers, member type, kind, whether it is actual and active, a description, the number of members, the traits its members share, annotations, and its electronic contacts.",
        "use": "Use for a household, a patient cohort, a team that is not a care team, or a group of devices. The group holds no relationships: members record a membership of the group, and patients a care relationship to it, in their own parties.",
        "misuse": "Not for an organisation or a department with a legal or administrative standing: use the template openEHR-DEMOGRAPHIC-ORGANISATION.t_organisation.v1. Not for a care team: use openEHR-DEMOGRAPHIC-GROUP.t_care_team.v1.",
        "keywords": ["group", "household", "cohort", "team"],
    }),
]
