"""Draw price animation frames and encode a silent MP4."""

import json
import math
import shutil
import subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 540, 960
FPS = 30
DURATION = 15


def load_fonts() -> dict[int, Any]:
    """Load reusable fonts for all animation frames.
    Fall back to Pillow's built-in font when necessary.
    """
    candidates = ('C:/Windows/Fonts/arialbd.ttf',
                  '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    path = next((p for p in candidates if Path(p).is_file()), None)
    return {n: ImageFont.truetype(path, n) if path else ImageFont.load_default(size=n)
            for n in (13, 15, 18, 20, 22, 25, 36, 42)}


def animation_progress(seconds: float) -> Decimal:
    """Calculate smooth interpolation between seconds three and twelve.
    Clamp the result to the range zero through one.
    """
    progress = max(0.0, min(1.0, (seconds - 3) / 9))
    return Decimal(str(progress * progress * (3 - 2 * progress)))


def draw_text(draw: ImageDraw.ImageDraw, fonts: dict[int, Any], y: int,
              text: str, size: int, color: str = 'white') -> None:
    """Draw horizontally centered text at the requested position.
    Reuse the supplied font cache for consistent rendering.
    """
    draw.text((WIDTH // 2, y), text, font=fonts[size], fill=color, anchor='mt')


def format_inr(value: Decimal) -> str:
    """Format a price using Indian digit grouping.
    Preserve two decimal places for currency values.
    """
    whole, fraction = f'{abs(value):.2f}'.split('.')
    tail, head = whole[-3:], whole[:-3]
    while head:
        tail = head[-2:] + ',' + tail
        head = head[:-2]
    return ('-' if value < 0 else '') + '₹' + tail + '.' + fraction


def draw_metal(draw: ImageDraw.ImageDraw, fonts: dict[int, Any],
               rates: dict[str, Any], key: str, y: int, seconds: float) -> None:
    """Draw the reference-style metal card and stacked bullion.
    Animate the price and the addition or removal of bars.
    """
    gold = key == 'gold'
    color = '#f4ce72' if gold else '#dce5f0'
    previous, current = rates[f'{key}_previous'], rates[f'{key}_current']
    delta = rates[f'{key}_change']
    progress = animation_progress(seconds)
    value = previous + (current - previous) * progress
    muted = '#b9c1cc'
    draw.rounded_rectangle((22, y, 518, y + 320), radius=20,
                           fill='#121820', outline='#343b45')
    draw_text(draw, fonts, y + 16, '24K GOLD' if gold else 'SILVER', 25, color)
    draw_text(draw, fonts, y + 49, 'PER GRAM' if gold else 'PER KG', 13, muted)
    for x, label, price, ink in [(146, 'YESTERDAY', previous, muted),
                                 (394, 'TODAY', value, color)]:
        draw.text((x, y+80), label, font=fonts[13], fill=muted, anchor='mt')
        draw.text((x, y+104), format_inr(price), font=fonts[22], fill=ink, anchor='mt')
    draw_text(draw, fonts, y+106, '→', 18, muted)
    draw.ellipse((140, y+257, 406, y+280), fill='#080c11')
    count = 4 + (round(2 * float(progress)) if delta > 0 else
                 -round(2 * float(progress)) if delta < 0 else 0)
    front, top, side = ('#efc465', '#ffe49b', '#88651f') if gold else ('#cbd7e4', '#edf4fc', '#637180')
    for index in range(count):
        x = 175
        yy = y+245-index*15
        if index == count-1 and delta and 0 < progress < 1:
            yy -= int(8*abs(math.sin(seconds*3)))
        draw.polygon([(x,yy),(x+155,yy),(x+155,yy+15),(x,yy+15)], fill=front, outline=top)
        draw.polygon([(x+155,yy),(x+191,yy-24),(x+191,yy-9),(x+155,yy+15)], fill=side)
        draw.polygon([(x,yy),(x+36,yy-24),(x+191,yy-24),(x+155,yy)], fill=top)
        if index == count-1:
            draw.text((270,yy-13), '999.9', font=fonts[13], fill=side, anchor='mm')
    trend = '#61d5a5' if delta > 0 else '#ff9292' if delta < 0 else muted
    difference = (current-previous)*progress
    label = ('₹0  |  UNCHANGED' if not delta else
             f'{"+" if delta > 0 else ""}{format_inr(difference)}  |  {delta*progress:+.2f}%')
    draw_text(draw, fonts, y+278, label, 22, trend)


def create_frame(rates: dict[str, Any], seconds: float, demo: bool,
                 fonts: dict[int, Any]) -> Image.Image:
    """Render a vertical frame matching the supplied reference layout.
    Label demonstration data clearly without altering production branding.
    """
    image = Image.new('RGB', (WIDTH, HEIGHT), '#080c11')
    draw = ImageDraw.Draw(image)
    previous = date.fromisoformat(rates['previous_date'])
    current = date.fromisoformat(rates['date'])
    draw_text(draw, fonts, 32, 'GOLD2LOLO', 18, '#d9b66a')
    draw_text(draw, fonts, 73, 'GOLD & SILVER', 36)
    draw_text(draw, fonts, 121, current.strftime('%d %B %Y').upper(), 18, '#b9c1cc')
    draw_text(draw, fonts, 151, f'{previous:%d %b}  →  {current:%d %b}'.upper(), 15, '#b9c1cc')
    if demo:
        draw_text(draw, fonts, 173, 'DEMO - NOT LIVE RATES', 13, '#ffb86b')
    draw_metal(draw, fonts, rates, 'gold', 190, seconds)
    draw_metal(draw, fonts, rates, 'silver', 530, seconds)
    draw_text(draw, fonts, 881, 'Source: Paytm (supplied rates)', 15, '#b9c1cc')
    draw_text(draw, fonts, 915, 'FOLLOW FOR DAILY UPDATES', 18, '#d9b66a')
    return image


def validate_video(path: Path) -> None:
    """Inspect the encoded MP4 with ffprobe.
    Require vertical Full HD, fifteen seconds and no audio stream.
    """
    result = subprocess.run(['ffprobe', '-v', 'error', '-show_streams',
                             '-show_format', '-of', 'json', str(path)],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f'ffprobe failed: {result.stderr}')
    info = json.loads(result.stdout)
    streams = info['streams']
    video = next((s for s in streams if s['codec_type'] == 'video'), {})
    if ((video.get('width'), video.get('height')) != (1080, 1920)
            or abs(float(info['format']['duration']) - DURATION) > 0.2
            or any(s['codec_type'] == 'audio' for s in streams)):
        raise RuntimeError('Video validation failed.')


def create_animation(rates: dict[str, Any], path: Path, demo: bool) -> None:
    """Stream generated frames to FFmpeg and validate the silent video.
    Replace the final output only after successful encoding and validation.
    """
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        raise RuntimeError('Install FFmpeg and ffprobe and add them to PATH.')
    fonts = load_fonts()
    temporary = path.with_name(path.stem + '.tmp.mp4')
    command = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo',
               '-pix_fmt', 'rgb24', '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS),
               '-i', '-', '-an', '-vf', 'scale=1080:1920', '-t', str(DURATION),
               '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast',
               '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(temporary)]
    try:
        with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
            if process.stdin is None:
                raise RuntimeError('FFmpeg input pipe unavailable.')
            try:
                for index in range(FPS * DURATION):
                    process.stdin.write(create_frame(rates, index / FPS, demo, fonts).tobytes())
            finally:
                process.stdin.close()
            if process.wait() != 0:
                raise RuntimeError('FFmpeg encoding failed.')
        validate_video(temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
