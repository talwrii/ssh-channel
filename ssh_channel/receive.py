#!/usr/bin/env python3
"""
ssh-channel-receive
Terminal proxy that intercepts OSC sequences and runs callbacks
"""

import sys
import os
import subprocess
import re
import select
import termios
import tty
import argparse
from pathlib import Path

class OSCInterceptor:
    
    def __init__(self, config_path=None):
        self.config_path = config_path or Path.home() / '.config' / 'ssh-channel.conf'
        self.handlers = {}
        self.load_config()
        
        # OSC sequence pattern: ESC ] <number> ; <data> BEL|ST
        self.osc_pattern = re.compile(rb'\x1b\](\d+);([^\x07\x1b]*?)(?:\x07|\x1b\\)', re.DOTALL)
    
    def load_config(self):
        """Load OSC handler configuration from simple format"""
        try:
            if self.config_path.exists():
                with open(self.config_path) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            # Format: osc_num:command or osc_num:command:passthrough
                            parts = line.split(':')
                            if len(parts) >= 2:
                                osc_num = int(parts[0])
                                command = parts[1]
                                passthrough = parts[2].lower() == 'true' if len(parts) > 2 else True
                                self.handlers[osc_num] = {
                                    'command': command,
                                    'passthrough': passthrough
                                }
        except Exception as e:
            print(f"Error loading config: {e}", file=sys.stderr)
    
    def handle_osc_sequence(self, osc_num, data):
        """Handle intercepted OSC sequence"""
        handler_config = self.handlers.get(osc_num, {})
        
        # Run callback script if configured
        if handler_config.get('command'):
            try:
                subprocess.run(
                    [handler_config['command'], str(osc_num)],
                    input=data,
                    text=True,
                    check=False
                )
            except Exception as e:
                print(f"Error running callback: {e}", file=sys.stderr)
        
        # Decide whether to pass through to terminal
        return handler_config.get('passthrough', True)
    
    def process_output(self, data):
        """Process command output, intercepting OSC sequences"""
        output = b''
        pos = 0
        
        for match in self.osc_pattern.finditer(data):
            # Add everything before the OSC sequence
            output += data[pos:match.start()]
            
            osc_num = int(match.group(1))
            osc_data = match.group(2).decode('utf-8', errors='ignore')
            
            # Handle the OSC sequence
            passthrough = self.handle_osc_sequence(osc_num, osc_data)
            
            # Include sequence in output if passthrough is enabled
            if passthrough:
                output += match.group(0)
            
            pos = match.end()
        
        # Add any remaining data after last match
        output += data[pos:]
        return output
    
    def run_command(self, command):
        """Run command with OSC interception"""
        try:
            # Save original terminal settings
            old_settings = termios.tcgetattr(sys.stdin.fileno())
            tty.setraw(sys.stdin.fileno())
            
            # Start the command
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                preexec_fn=os.setsid
            )
            
            while True:
                # Use select to handle both stdin and process output
                ready, _, _ = select.select([sys.stdin, process.stdout], [], [], 0.1)
                
                # Forward input from stdin to process
                if sys.stdin in ready:
                    try:
                        char = os.read(sys.stdin.fileno(), 1)
                        process.stdin.write(char)
                        process.stdin.flush()
                    except:
                        break
                
                # Process output from command
                if process.stdout in ready:
                    data = process.stdout.read(4096)
                    if not data:
                        break
                    
                    # Intercept and process OSC sequences
                    processed_data = self.process_output(data)
                    
                    # Send to terminal
                    sys.stdout.buffer.write(processed_data)
                    sys.stdout.flush()
                
                # Check if process is still running
                if process.poll() is not None:
                    break
            
            # Clean up
            process.terminate()
            return process.wait()
            
        finally:
            # Restore terminal settings
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_settings)

def main():
    parser = argparse.ArgumentParser(description='Run command with OSC sequence interception')
    parser.add_argument('command', nargs='+', help='Command to run')
    parser.add_argument('--config', help='Config file path')
    
    args = parser.parse_args()
    
    interceptor = OSCInterceptor(args.config)
    exit_code = interceptor.run_command(args.command)
    sys.exit(exit_code)

if __name__ == '__main__':
    main()