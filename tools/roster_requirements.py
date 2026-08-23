"""Authoritative collection invariants for the Maple Myth roster.

These names are intentionally English canonical/alias forms.  The validator accepts
either the English title, English display name, or an English alias, but each required
story character still has to be represented by its own roster row.  The only exception
is ``Sirens``: Greek sources describe a group, so an individually named Siren may carry
the ``Sirens`` alias and satisfy the requirement without adding a group/object row.
"""

WIKIDATA_CLASSES = (
    "Q22988604",  # mythological Greek character
    "Q22989102",  # Greek deity
    "Q11688446",  # Roman deity
)

TROJAN_WAR_REQUIRED = (
    "Achilles",
    "Hector",
    "Paris",
    "Helen",
    "Priam",
    "Hecuba",
    "Andromache",
    "Cassandra",
    "Agamemnon",
    "Menelaus",
    "Patroclus",
    "Ajax the Great",
    "Ajax the Lesser",
    "Odysseus",
    "Diomedes",
    "Nestor",
    "Aeneas",
    "Sarpedon",
    "Glaucus",
    "Briseis",
    "Chryseis",
    "Calchas",
    "Sinon",
    "Laocoön",
    "Antenor",
    "Deiphobus",
    "Troilus",
    "Polyxena",
    "Neoptolemus",
    "Philoctetes",
    "Penthesilea",
    "Memnon",
    "Idomeneus",
    "Teucer",
    "Astyanax",
    "Helenus",
)

ODYSSEY_REQUIRED = (
    "Penelope",
    "Telemachus",
    "Laertes",
    "Eurycleia",
    "Mentor",
    "Polyphemus",
    "Circe",
    "Calypso",
    "Nausicaa",
    "Alcinous",
    "Arete",
    "Tiresias",
    "Aeolus",
    "Scylla",
    "Charybdis",
    "Sirens",
    "Antinous",
    "Eurymachus",
    "Eumaeus",
    "Melanthius",
    "Elpenor",
    "Demodocus",
    "Hermes",
    "Argos",
    "Eurylochus",
)

CORE_REQUIRED = (
    "Zeus",
    "Hera",
    "Poseidon",
    "Demeter",
    "Athena",
    "Apollo",
    "Artemis",
    "Ares",
    "Aphrodite",
    "Hephaestus",
    "Dionysus",
    "Hestia",
    "Hades",
    "Persephone",
    "Heracles",
    "Perseus",
    "Theseus",
    "Jason",
    "Medea",
    "Oedipus",
    "Orpheus",
    "Cronus",
    "Rhea",
    "Gaia",
    "Uranus",
    "Prometheus",
    "Charon",
    "Typhon",
    "Echidna",
    "Theban Sphinx",
    "Castor",
    "Pollux",
)

REQUIRED_BY_STORY = {
    "trojan-war": TROJAN_WAR_REQUIRED,
    "odyssey": ODYSSEY_REQUIRED,
}

ALL_REQUIRED = tuple(dict.fromkeys(CORE_REQUIRED + TROJAN_WAR_REQUIRED + ODYSSEY_REQUIRED))

OUT_OF_SCOPE_NAMES = {
    "lucifer",
    "satan",
    "jesus",
    "kraken",  # modern/pop-culture Kraken is represented, if noted, by Greek Cetus.
}

ACCEPTED_LICENSE_FAMILIES = (
    "Public Domain",
    "CC0",
    "CC BY",
    "CC BY-SA",
)
