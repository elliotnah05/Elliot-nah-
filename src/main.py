import sys

from analyst import generate_analysis
from market import get_all_market_data
from telegram import send_update


def main():
    print("=== Daily Market Update Bot ===")

    print("\n[1/3] Fetching market data...")
    try:
        data = get_all_market_data()
    except Exception as e:
        print(f"FATAL: market data fetch failed — {e}")
        sys.exit(1)

    print(f"\n[2/3] Generating analysis with Claude ({len(data['us_picks'])} US picks, {len(data['sg_picks'])} SG picks)...")
    try:
        analysis = generate_analysis(data)
    except Exception as e:
        print(f"FATAL: Claude analysis failed — {e}")
        sys.exit(1)

    print("\n[3/3] Sending to Telegram...")
    if not send_update(analysis):
        print("FATAL: Telegram send failed")
        sys.exit(1)

    print("\nDone. Daily market brief sent successfully.")


if __name__ == "__main__":
    main()
