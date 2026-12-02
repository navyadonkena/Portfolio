
import requests
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from collections import deque
from urllib.parse import quote

# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_URL = "https://raw.githubusercontent.com/navyadonkena/Portfolio/main/Logos/"

LOGOS = [
    "Payoneer logo.png",
    "Asymbl.png",
    "Cisco.png",
    "Everstage.png",
    "skuad.png",
    "TCS.png",
    "RevvGrowth.jpg",
    "Proxidize.png",
    "RTS Labs logo.webp",
    "Locus.png",
    "Cloudfiles.png",
    "AccusourceHR logo.png",
    "HighRev.png",
    "Limelight logo.png",
    "Mailora.png",
    "Mailreach.jpg",
    "MassMailer.png",
    "Metaviewer logo.png",
    "Onenought.one.png",
    "Ovaledge.png",
    "PowerRouter.png",
    "powerdmarc.png",
    "Sesat.jpg",
    "Tripledart.png",
    "Workfall.png",
    "cygnet.png",
    "rategain.jpg",
]

# Background and layout
BG = (255, 255, 255)
TEXT = (65,65, 65)

CANVAS_W = 1200
HEADER_H = 42
STRIP_H = 76

# Every logo gets exactly the same slot.
SLOT_W = 148
SLOT_H = 64

# Maximum visible logo dimensions.
# Logos retain their original aspect ratio.
LOGO_MAX_W = 112
LOGO_MAX_H = 34

# Animation
FRAME_COUNT = 400
FRAME_DURATION = 300


# ==========================================
# 2. REMOVE WHITE BACKGROUND FROM EDGES
# ==========================================

def remove_white_edges(img):

    img = img.convert("RGBA")
    pixels = img.load()

    width, height = img.size
    visited = set()
    queue = deque()

    def is_white(x, y):
        r, g, b, a = pixels[x, y]

        return (
            a > 0
            and r > 238
            and g > 238
            and b > 238
        )

    # Start flood fill from all four edges.
    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))

    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))

    while queue:

        x, y = queue.popleft()

        if (x, y) in visited:
            continue

        visited.add((x, y))

        if not is_white(x, y):
            continue

        pixels[x, y] = (255, 255, 255, 0)

        neighbours = [
            (x + 1, y),
            (x - 1, y),
            (x, y + 1),
            (x, y - 1)
        ]

        for nx, ny in neighbours:

            if (
                0 <= nx < width
                and 0 <= ny < height
                and (nx, ny) not in visited
            ):
                queue.append((nx, ny))

    return img


# ==========================================
# 3. DOWNLOAD AND NORMALIZE EACH LOGO
# ==========================================

def prepare_logo(filename):

    url = BASE_URL + quote(filename)

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    img = Image.open(
        BytesIO(response.content)
    ).convert("RGBA")

    # Reduce large source images before processing.
    img.thumbnail((1200, 600), Image.Resampling.LANCZOS)

    # Remove white background connected to the edges.
    img = remove_white_edges(img)

    # Trim transparent margins.
    bbox = img.getbbox()

    if bbox:
        img = img.crop(bbox)

    # Fit every logo into the same visual area.
    img.thumbnail(
        (LOGO_MAX_W, LOGO_MAX_H),
        Image.Resampling.LANCZOS
    )

    # Create an identical transparent slot.
    slot = Image.new(
        "RGBA",
        (SLOT_W, SLOT_H),
        (0, 0, 0, 0)
    )

    # Centre the logo horizontally and vertically.
    x = (SLOT_W - img.width) // 2
    y = (SLOT_H - img.height) // 2

    slot.alpha_composite(img, (x, y))

    return slot


# ==========================================
# 4. DOWNLOAD ALL LOGOS
# ==========================================

print("\nDownloading and preparing logos...\n")

logo_slots = []

for filename in LOGOS:

    try:

        logo = prepare_logo(filename)
        logo_slots.append(logo)

        print("Loaded:", filename)

    except Exception as error:

        print("Could not load:", filename)
        print("Reason:", error)


if not logo_slots:

    raise RuntimeError(
        "No logos were downloaded. Check the repository paths."
    )


print("\nSuccessfully loaded", len(logo_slots), "logos.")


# ==========================================
# 5. CREATE THE CONTINUOUS LOGO BELT
# ==========================================

belt_width = len(logo_slots) * SLOT_W

belt = Image.new(
    "RGBA",
    (belt_width, SLOT_H),
    (0, 0, 0, 0)
)

for index, logo in enumerate(logo_slots):

    x = index * SLOT_W

    belt.alpha_composite(
        logo,
        (x, 0)
    )


# Duplicate the belt for seamless scrolling.
double_belt = Image.new(
    "RGBA",
    (belt_width * 2, SLOT_H),
    (0, 0, 0, 0)
)

double_belt.alpha_composite(belt, (0, 0))
double_belt.alpha_composite(belt, (belt_width, 0))


# ==========================================
# 6. CREATE THE ANIMATED FRAMES
# ==========================================

print("\nCreating scrolling animation...\n")

try:

    font = ImageFont.truetype(
        "DejaVuSans.ttf",
        15
    )

except OSError:

    font = ImageFont.load_default()


frames = []

for frame_number in range(FRAME_COUNT):

    # One complete belt movement per animation loop.
    offset = int(
        frame_number * belt_width / FRAME_COUNT
    )

    frame = Image.new(
        "RGBA",
        (CANVAS_W, HEADER_H + STRIP_H),
        BG + (255,)
    )

    draw = ImageDraw.Draw(frame)

    heading = "Some of the amazing teams I've worked with"

    bounds = draw.textbbox(
        (0, 0),
        heading,
        font=font
    )

    text_width = bounds[2] - bounds[0]

    draw.text(
        (
            (CANVAS_W - text_width) // 2,
            11
        ),
        heading,
        font=font,
        fill=TEXT + (255,)
    )

    # Extract the visible section of the moving belt.
    strip = double_belt.crop((
        offset,
        0,
        offset + CANVAS_W,
        SLOT_H
    ))

    # Composite transparent logos over the dark background.
    frame.alpha_composite(
        strip,
        (0, HEADER_H + 6)
    )

    # Convert to GIF-compatible palette.
    gif_frame = frame.convert("RGB").quantize(
        colors=256,
        method=Image.Quantize.MEDIANCUT
    )

    frames.append(gif_frame)

    if frame_number % 20 == 0:
        print("Generated frame:", frame_number)


# ==========================================
# 7. EXPORT THE FINAL GIF
# ==========================================

OUTPUT_FILE = "company-logos.gif"

frames[0].save(
    OUTPUT_FILE,
    save_all=True,
    append_images=frames[1:],
    duration=FRAME_DURATION,
    loop=0,
    optimize=True,
    disposal=2
)

print("\n================================")
print("SUCCESS!")
print("================================")
print("Output:", OUTPUT_FILE)
print("Logos:", len(logo_slots))
print("Logo slot:", SLOT_W, "x", SLOT_H)
print("Animation frames:", FRAME_COUNT)
print("Animation duration:", FRAME_COUNT * FRAME_DURATION / 1000, "seconds")
print("\nYour animated logo strip is ready!")
