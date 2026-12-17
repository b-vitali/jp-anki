
from pathlib import Path
import csv
import re
from html import escape


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

CARDS_DIR = Path("cards")
OUTPUT_DIR = Path("output")

OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "japanese.tsv"


# --------------------------------------------------
# STORAGE
# --------------------------------------------------

seen_keys = {}
cards = []


# --------------------------------------------------
# HTML FIELD EXTRACTION
# --------------------------------------------------

def get_field(block, field):
    pattern = rf"<{field}>(.*?)</{field}>"

    match = re.search(
        pattern,
        block,
        re.DOTALL
    )

    return match.group(1).strip() if match else ""


# --------------------------------------------------
# FURIGANA CONVERSION
# --------------------------------------------------

def convert_furigana(text):
    """
    Convert Japanese furigana notation:

        夢「ゆめ」 -> <ruby>夢<rt>ゆめ</rt></ruby>
        細「ほそ」い -> <ruby>細<rt>ほそ</rt></ruby>い
    """

    pattern = r'([一-龯々〆ヵヶ]+)「([^「」]+)」'

    def replace(match):

        kanji = escape(match.group(1))
        reading = escape(match.group(2))

        return (
            f"<ruby>{kanji}"
            f"<rt>{reading}</rt>"
            f"</ruby>"
        )

    return re.sub(
        pattern,
        replace,
        text
    )


# --------------------------------------------------
# JAPANESE TEXT FORMATTING
# --------------------------------------------------

def format_japanese_text(text):

    # Convert furigana into ruby HTML
    text = convert_furigana(text)

    # Split into lines
    lines = text.splitlines()

    # Remove empty lines and wrap each line in <p>
    paragraphs = []

    for line in lines:

        line = line.strip()

        if line:
            paragraphs.append(
                f"<p>{line}</p>"
            )

    return "\n".join(paragraphs)


# --------------------------------------------------
# READ ALL SONG FILES
# --------------------------------------------------

for file in sorted(CARDS_DIR.rglob("*.html")):

    # Skip special files
    if file.stem == "NewChapter":
        continue

    # Extract author and song from filename
    # Example: YUI_GoodbyeDays.html

    if "_" not in file.stem:
        raise ValueError(
            f"Filename must follow author_song format: {file}"
        )

    author, song = file.stem.rsplit("_", 1)

    # Read HTML
    html = file.read_text(
        encoding="utf-8"
    )

    # Remove HTML comments
    html = re.sub(
        r"<!--.*?-->",
        "",
        html,
        flags=re.DOTALL
    )

    # Find all cards
    card_blocks = re.findall(
        r"<card\b([^>]*)>(.*?)</card>",
        html,
        re.DOTALL
    )

    # --------------------------------------------------
    # PROCESS CARDS
    # --------------------------------------------------

    for card_number, (attributes, block) in enumerate(
        card_blocks,
        start=1
    ):

        location = f"{file} (card #{card_number})"

        # --------------------------------------------------
        # GENERATE UNIQUE KEY
        # --------------------------------------------------

        # Example:
        # YUI:GoodbyeDays:01
        # YUI:GoodbyeDays:02
        # YUI:GoodbyeDays:03

        card_id = (
            f"{author}:{song}:{card_number}"
        )

        # Check duplicate ID
        if card_id in seen_keys:

            raise ValueError(
                f"Duplicate ID: '{card_id}'\n"
                f"First found: {seen_keys[card_id]}\n"
                f"Found again: {location}"
            )

        seen_keys[card_id] = location

        # --------------------------------------------------
        # EXTRACT FIELDS
        # --------------------------------------------------

        front = get_field(block, "front")
        answer = get_field(block, "answer")
        figure = get_field(block, "figure")
        tags = get_field(block, "tags")

        # --------------------------------------------------
        # FORMAT FIELDS
        # --------------------------------------------------

        front = format_japanese_text(front)

        answer = format_japanese_text(answer)

        # Convert figure to HTML
        if figure:
            figure = (
                f'<img src="{escape(figure, quote=True)}">'
            )

        # --------------------------------------------------
        # COLLECT CARD
        # --------------------------------------------------

        cards.append([
            # Unique key
            card_id,
            # Numerical position within the song
            card_number,
            # Japanese
            front,
            # Translation
            answer,
            # Author
            author,
            # Song
            song,
            # Tags
            tags
        ])


# --------------------------------------------------
# SORT CARDS
# --------------------------------------------------

# Sort by:
# 1. Author
# 2. Song
# 3. Numerical position

cards.sort(
    key=lambda card: (
        card[4],
        card[5],
        card[1]
    )
)


# --------------------------------------------------
# EXPORT ONE TSV
# --------------------------------------------------

with OUTPUT_FILE.open(
    "w",
    encoding="utf-8",
    newline=""
) as f:

    writer = csv.writer(
        f,
        delimiter="\t",
        quoting=csv.QUOTE_MINIMAL
    )

    writer.writerows(cards)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("----------------------------------------")
print("ANKI EXPORT COMPLETED")
print("----------------------------------------")

print(f"Exported cards: {len(cards)}")

print(f"Unique IDs: {len(seen_keys)}")

print(f"Output file: {OUTPUT_FILE}")

print("----------------------------------------")
