#!/usr/bin/env python3
"""
ssh-channel-send
Send data back through SSH using OSC 52 escape sequences
"""

import sys
import base64
import argparse

def send_osc_data(data, osc_num=52):
    """Send data via OSC sequence"""
    if osc_num == 52:
        # OSC 52 clipboard - encode as base64
        b64_data = base64.b64encode(data.encode('utf-8')).decode('ascii')
        osc_data = f"c;{b64_data}"
    else:
        # Other OSC sequences - send data directly
        osc_data = data
    
    # Send OSC sequence: ESC ] <num> ; <data> BEL
    osc_sequence = f"\033]{osc_num};{osc_data}\007"
    sys.stdout.write(osc_sequence)
    sys.stdout.flush()

def main():
    parser = argparse.ArgumentParser(description='Send data via OSC sequences')
    parser.add_argument('type', help='Data type (message, clipboard, notification, etc.)')
    parser.add_argument('data', nargs='*', help='Data to send (or read from stdin)')
    parser.add_argument('--osc', type=int, default=52, help='OSC sequence number (default: 52 for clipboard)')
    
    args = parser.parse_args()
    
    # Get data from arguments or stdin
    if args.data:
        data = ' '.join(args.data)
    else:
        data = sys.stdin.read().strip()
    
    if not data:
        print("No data to send", file=sys.stderr)
        sys.exit(1)
    
    # Add type prefix for handler routing
    prefixed_data = f"{args.type}:{data}"
    
    # Send via OSC
    send_osc_data(prefixed_data, args.osc)
    
    print(f"Sent {len(data)} bytes as {args.type}", file=sys.stderr)

if __name__ == '__main__':
    main()