from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont, ImageOps


def _load_font(size):
    for name in ('arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def create_marked_paper(submission):
    """Draw a tick or cross beside each answer and the score at the top."""
    img = Image.open(submission.paper.path)
    img = ImageOps.exif_transpose(img).convert('RGB')
    width, height = img.size
    draw = ImageDraw.Draw(img)

    size = max(30, int(width * 0.05))
    thickness = max(4, int(width * 0.008))
    x = int(width * 0.90)

    for answer in submission.answers.all():
        if answer.y_position is None:
            continue
        y = int(answer.y_position * height)
        if answer.is_correct:
            draw.line(
                [(x - size * 0.5, y), (x - size * 0.15, y + size * 0.4), (x + size * 0.5, y - size * 0.4)],
                fill=(0, 150, 0), width=thickness,
            )
        else:
            half = size * 0.4
            draw.line([(x - half, y - half), (x + half, y + half)], fill=(210, 0, 0), width=thickness)
            draw.line([(x - half, y + half), (x + half, y - half)], fill=(210, 0, 0), width=thickness)

    font = _load_font(int(width * 0.07))
    text = f'{submission.score:g}/{submission.total:g}'
    box = draw.textbbox((20, 20), text, font=font)
    draw.rectangle((box[0] - 10, box[1] - 10, box[2] + 10, box[3] + 10), fill='white', outline=(210, 0, 0), width=3)
    draw.text((20, 20), text, fill=(210, 0, 0), font=font)

    buffer = BytesIO()
    img.save(buffer, 'JPEG', quality=90)
    submission.marked_paper.save(f'marked_{submission.pk}.jpg', ContentFile(buffer.getvalue()), save=True)