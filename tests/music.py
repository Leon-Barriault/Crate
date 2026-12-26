"""An invented record collection. No real artist, no real album."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Record:
    key: str
    title: str
    artist: str
    year: int
    label: str
    genre: str
    cover: str
    colors: tuple[str, str, str, str]  # top left, top right, bottom left, bottom right
    sound: str  # which file is behind the songs
    songs: tuple[str, ...]


RECORDS = (
    Record("100", "Low Orbit Lullabies", "Halden Radio", 2024, "Night Desk", "Ambient", "low-orbit",
           ("132245", "152348", "1c2b49", "1c2948"), "song.flac",
           ("Undock", "Two Moons Over Breakfast", "Soft Landing", "Relay", "Ninety Minutes Dark",
            "The Good Antenna", "Drift Log", "Window Seat", "Hum of the Hull", "Reentry",
            "Splashdown", "Quarantine Waltz", "Home Frequency")),
    Record("110", "Grande marée", "Les Goélands", 2021, "Quai Records", "Folk", "grande-maree",
           ("d2d1ab", "d2be9a", "185e6d", "1a5e6c"), "song.flac",
           ("Marnage", "L’heure bleue", "Cap au nord", "Sel", "Les bouées", "Phare éteint",
            "Vent d’est", "Grande marée", "Amarres")),
    Record("120", "Paper Boats", "The Night Bakers", 2019, "Second Rise", "Indie", "paper-boats",
           ("dc5c46", "dc5c41", "db593d", "dc5f4a"), "song.mp3",
           ("Fold Along the Line", "Puddle Regatta", "Red Crayon Harbour", "Paper Boats",
            "Who Moved the River?", "Gutter Stars", "Low Tide, High Street", "Float", "Dry Dock")),
    Record("130", "Petites bêtes", "Les Ratons Laveurs", 2022, "Cabane", "Enfants", "petites-betes",
           ("a3b9a5", "abc490", "689ab1", "94babb"), "song.mp3",
           ("La coccinelle comptable", "Fourmi, fourmi", "Le bal des lucioles", "Six pattes",
            "Où dort le hanneton ?", "Chenille en retard", "Araignée du matin",
            "Bourdon gourmand")),
    Record("140", "Kilowattheure", "Voltage Ouest", 2023, "Haute Tension", "Rock", "kilowattheure",
           ("e3b92e", "dab32d", "e5bd2c", "edc12d"), "song.flac",
           ("Disjoncteur", "Ligne à haute tension", "Kilowattheure", "Panne sèche", "AC/DC",
            "Compteur intelligent", "Court-circuit", "Mise à la terre", "Rallonge")),
    Record("150", "The Long Way Home Again", "Okapi Choir", 2018, "Detour", "Soul", "long-way-home",
           ("602d67", "602d67", "4f2d4b", "4a2949"), "song.flac",
           ("Last Exit", "Gas Station Hymn", "The Long Way Home Again", "Passenger Side",
            "Radio Between Towns", "Tail Lights", "Mile Marker 9", "Porch Light")),
    Record("160", "Greenhouse Weather", "Mirelle & Co.", 2020, "Seedling", "Pop", "greenhouse",
           ("3b7446", "506e45", "608a49", "5f8749"), "song.flac",
           ("Condensation", "Ninety Percent Chance of Ferns", "Greenhouse Weather", "Overwatered",
            "Tomato Season", "Glass Roof", "Compost Heart", "Frost Warning")),
    Record("170", "Field Recordings From a Kitchen", "The Cartographers", 2016, "Legend", "Jazz",
           "kitchen", ("917b63", "b17553", "8f735d", "878475"), "song.m4a",
           ("Kettle", "Drawer of Unknown Things", "Rain on the Range Hood", "Three Spoons",
            "Refrigerator in B Flat", "Midnight Cereal", "The Good Knife")),
    Record("180", "Rue Principale", "Trio Rivière", 2012, "Rang 4", "Trad", "rue-principale",
           ("6a7388", "626d84", "7f4437", "864f3c"), "song.flac",
           ("Quincaillerie", "Le facteur danse", "Rue Principale", "Chez Rita", "Reel du stop",
            "Banc public", "Vitrine de Noël")),
    Record("190", "Second Moon", "Halden Radio", 2021, "Night Desk", "Ambient", "second-moon",
           ("403543", "281b2c", "b6808c", "b17681"), "song.flac",
           ("First Moon", "Second Moon", "Tide Tables", "Pale Traffic", "Eclipse for Beginners")),
    Record("200", "Snow Day Forecast", "The Night Bakers", 2017, "Second Rise", "Indie", "snow-day",
           ("bad9ea", "bbd9ea", "dcebf5", "d2d7e0"), "song.mp3",
           ("Bus Cancelled", "Mittens on the Radiator", "Snow Day Forecast", "Plow at 6 A.M.",
            "Hot Chocolate Economics", "Angel, Front Yard", "Thaw")),
    Record("210", "Dix minutes au soleil", "Various Artists", 2015, "Terrasse", "Compilation",
           "dix-minutes", ("fdbc76", "fdbc76", "fdbc76", "fdbc76"), "song.flac",
           ("Parasol", "Limonade", "Crème solaire", "Sieste", "Glaçons", "Coup de chaleur")),
)  # fmt: skip

# A compilation names the singer of each song.
SINGERS = {"210": ("Les Goélands", "Mirelle & Co.", "Voltage Ouest", "Trio Rivière", "Okapi Choir",
                   "Les Ratons Laveurs")}  # fmt: skip
