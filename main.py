"""Generate silent daily gold and silver Shorts and publishing metadata."""

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from animation import create_animation

IST = timezone(timedelta(hours=5, minutes=30))
PRICE_KEYS = ('gold_previous', 'gold_current', 'silver_previous', 'silver_current')


def percentage_change(previous: Decimal, current: Decimal) -> Decimal:
    """Calculate the percentage change between two positive prices.
    Return a Decimal to preserve financial precision.
    """
    return (current - previous) / previous * 100


def load_rates(path: Path, demo: bool) -> dict[str, Any]:
    """Read and validate price data from a JSON file.
    Require current IST dates and manual verification in production.
    """
    raw = json.loads(path.read_text(encoding='utf-8'), parse_float=Decimal)
    if raw['source'] != 'Paytm' or raw['gold_unit'] != 'INR/g' or raw['silver_unit'] != 'INR/g':
        raise ValueError('Expected Paytm and INR/g input for both metals.')
    entries = raw['rates']
    dates = [date.fromisoformat(item['date']) for item in entries]
    if len(entries) < 2 or len(set(dates)) != len(dates):
        raise ValueError('At least two distinct dates are required.')
    previous, current = sorted(entries, key=lambda item: date.fromisoformat(item['date']))[-2:]
    current_date = date.fromisoformat(current['date'])
    if (current_date - date.fromisoformat(previous['date'])).days != 1:
        raise ValueError('Provide consecutive daily records.')
    if not demo and (current_date != datetime.now(IST).date() or
                     any(item.get('verified') is not True for item in (previous, current))):
        raise ValueError('Both daily records must be verified and latest date must be today IST.')
    rates = {'date': current['date'], 'previous_date': previous['date'], 'source': raw['source']}
    for key in ('gold', 'silver'):
        for label, item in [('previous', previous), ('current', current)]:
            value = Decimal(str(item[key]))
            if not value.is_finite() or value <= 0 or value > 1000000:
                raise ValueError(f'Invalid {key} price.')
            rates[f'{key}_{label}'] = value * (1000 if key == 'silver' else 1)
    return rates


def build_price_data(rates: dict[str, Any]) -> dict[str, Any]:
    """Build a new mapping with calculated price movements.
    Leave the original input mapping unchanged.
    """
    return {
        **rates,
        'gold_change': percentage_change(rates['gold_previous'], rates['gold_current']),
        'silver_change': percentage_change(rates['silver_previous'], rates['silver_current']),
    }


def generate_metadata(rates: dict[str, Any], demo: bool) -> dict[str, Any]:
    """Create a YouTube title, description and tags from supplied rates.
    Label demonstration data and avoid invented market information.
    """
    current = date.fromisoformat(rates['date']).strftime('%d %B %Y')
    previous = date.fromisoformat(rates['previous_date']).strftime('%d %B %Y')
    prefix = 'DEMO - ' if demo else ''
    return {
        'title': f'{prefix}Gold & Silver Price Update | {current} #Shorts',
        'description': (
            f'{prefix}Gold and silver rates in India\n'
            f'Compared: {previous} to {current}\n\n'
            f"24K Gold (INR/g): {rates['gold_previous']:,.2f} to "
            f"{rates['gold_current']:,.2f} ({rates['gold_change']:+.2f}%)\n"
            f"Silver (INR/kg): {rates['silver_previous']:,.2f} to "
            f"{rates['silver_current']:,.2f} ({rates['silver_change']:+.2f}%)\n"
            f"Source: {rates['source']}\n"
            'Rates vary by provider. Informational only.\n'
            '#GoldRateToday #SilverRateToday #India #Shorts'
        ),
        'tags': ['gold rate today', 'silver rate today', '24 carat gold',
                 'gold price india', 'silver price india', 'shorts'],
    }


def main() -> None:
    """Run input validation, calculations, animation and metadata export.
    Report actionable errors and exit unsuccessfully when generation fails.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', action='store_true', help='Use sample rates.')
    parser.add_argument('--upload', action='store_true', help='Upload privately only.')
    args = parser.parse_args()
    if args.demo and args.upload:
        parser.error('Demo uploads are forbidden.')
    root = Path(__file__).resolve().parent
    try:
        rates = build_price_data(load_rates(root / ('demo.json' if args.demo else 'rates.json'), args.demo))
        metadata = generate_metadata(rates, args.demo)
        output = root / 'output'
        output.mkdir(exist_ok=True)
        name = 'demo' if args.demo else rates['date']
        video_path = output / f'{name}.mp4'
        create_animation(rates, video_path, args.demo)
        metadata_path = output / f'{name}.json'
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding='utf-8')
        if args.upload:
            from youtube_upload import upload_private_video
            upload_private_video(video_path, metadata, rates['date'])
        print(f'Video: {video_path}\nMetadata: {metadata_path}')
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation, RuntimeError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
