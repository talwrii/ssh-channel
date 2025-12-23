#!/usr/bin/env python3
"""
ssh-channel-send
Simple message sender via SSH data channel
"""

import sys
import argparse
from pathlib import Path

# Import our data channel sender
sys.path.insert(0, str(Path(__file__).parent))
try:
    from ssh_data_channel_send import DataChannelSender
except ImportError:
    # Fallback to the exact filename
    import importlib.util
    spec = importlib.util.spec_from_file_location("sender", Path(__file__).parent / "ssh-data-channel-send.py")
    sender_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sender_module)
    DataChannelSender = sender_module.DataChannelSender

def main():
    parser = argparse.ArgumentParser(description='Send message via SSH data channel')
    parser.add_argument('message', nargs='*', help='Message to send (or read from stdin)')
    parser.add_argument('--host', default='localhost', help='Target host')
    parser.add_argument('--type', default='clipboard', 
                       help='Message type (clipboard, notification, log)')
    parser.add_argument('--file', help='Send file content instead of message')
    
    args = parser.parse_args()
    
    sender = DataChannelSender(args.host)
    
    try:
        if args.file:
            # Send file
            filepath = Path(args.file)
            if not filepath.exists():
                print(f"File not found: {filepath}", file=sys.stderr)
                sys.exit(1)
            
            sender.send_file(args.type, filepath)
            print(f"Sent file {filepath} as {args.type}")
            
        elif args.message:
            # Send from arguments
            message = ' '.join(args.message)
            sender.send_single(args.type, message)
            print(f"Sent message as {args.type}")
            
        else:
            # Send from stdin
            message = sys.stdin.read().strip()
            if message:
                sender.send_single(args.type, message)
                print(f"Sent message as {args.type}")
                
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
