#!/usr/bin/env python3
"""
E1.31 (sACN) to RemoteLightServer Bridge
Receives E1.31 DMX data and converts it to RemoteLightServer JSON format.

Requirements:
    pip install sacn

Usage:
    python bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 60
"""

import socket
import json
import argparse
import sys
import time
from typing import List, Tuple

try:
    import sacn
except ImportError:
    print("ERROR: sacn library not found!")
    print("Install it with: pip install sacn")
    sys.exit(1)


class RemoteLightClient:
    """Client for sending data to RemoteLightServer"""
    
    def __init__(self, hostname: str, port: int = 20002):
        self.hostname = hostname
        self.port = port
        self.socket = None
        self.connected = False
    
    def connect(self) -> bool:
        """Connect to RemoteLightServer"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5)
            self.socket.connect((self.hostname, self.port))
            self.connected = True
            print(f"✓ Connected to RemoteLightServer at {self.hostname}:{self.port}")
            return True
        except Exception as e:
            print(f"✗ Connection failed: {e}")
            return False
    
    def rgb_to_value(self, r: int, g: int, b: int) -> int:
        """
        Convert RGB to RemoteLight value format (Java Color.getRGB())
        Format: (R << 16) | (G << 8) | B
        Returns signed 32-bit integer
        """
        value = (r << 16) | (g << 8) | b
        if value > 2147483647:
            value = value - 4294967296
        return value
    
    def send_pixels(self, pixels: List[Tuple[int, int, int]]) -> bool:
        """
        Send pixel array to RemoteLightServer
        pixels: List of (r, g, b) tuples
        """
        if not self.connected or not self.socket:
            print("✗ Not connected to RemoteLightServer!")
            return False
        
        try:
            json_array = []
            for pixel in pixels:
                r, g, b = pixel
                value = self.rgb_to_value(r, g, b)
                json_array.append({"value": value, "falpha": 0.0})
            
            json_str = json.dumps(json_array, separators=(',', ':'))
            
            self.socket.sendall((json_str + '\n').encode('utf-8'))
            return True
        except Exception as e:
            print(f"✗ Send failed: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Close connection"""
        if self.socket:
            self.socket.close()
            self.socket = None
            self.connected = False
            print("Disconnected from RemoteLightServer")


class E131Bridge:
    """Bridge between E1.31 (sACN) and RemoteLightServer"""
    
    def __init__(self, server_host: str, universe: int, pixels: int, 
                 start_address: int = 1, port: int = 20002, channel_order: str = 'RGB'):
        self.server_host = server_host
        self.universe = universe
        self.pixels = pixels
        self.start_address = start_address 
        self.port = port
        self.channel_order = channel_order.upper()  # RGB, RBG, GRB, GBR, BRG, BGR
        
        self.rl_client = RemoteLightClient(server_host, port)
        self.receiver = None
        self.running = False
    
    def start(self):
        """Start the bridge"""
        print("=" * 60)
        print("E1.31 to RemoteLightServer Bridge")
        print("=" * 60)
        print(f"RemoteLightServer: {self.server_host}:{self.port}")
        print(f"E1.31 Universe: {self.universe}")
        print(f"Pixels: {self.pixels}")
        print(f"DMX Start Address: {self.start_address}")
        print(f"Channel Order: {self.channel_order}")
        print("=" * 60)
        
        
        if not self.rl_client.connect():
            print("Failed to connect to RemoteLightServer. Exiting.")
            return False
        
        
        try:
            self.receiver = sacn.sACNreceiver()
            self.receiver.start()
            self.receiver.join_multicast(self.universe)
            
            self.receiver.register_listener('universe', self.on_dmx_data, universe=self.universe)
            
            self.running = True
            print(f"\n✓ Listening for E1.31 data on universe {self.universe}")
            print("Press Ctrl+C to stop...\n")
            
            try:
                while self.running:
                    time.sleep(0.1)
            except KeyboardInterrupt:
                print("\n\nStopping bridge...")
            
            return True
        except Exception as e:
            print(f"✗ Failed to start E1.31 receiver: {e}")
            return False
        finally:
            self.stop()
    
    def on_dmx_data(self, packet):
        """
        Callback when E1.31 DMX data is received
        packet: sacn.DataPacket object
        """
        if not self.running:
            return
        
        try:
            if hasattr(packet, 'dmxData'):
                dmx_data = packet.dmxData
            elif hasattr(packet, 'data'):
                dmx_data = packet.data
            else:
                dmx_data = packet
            
            pixels = []
            for i in range(self.pixels):
                dmx_addr = self.start_address + (i * 3) - 1 
                
                if dmx_addr + 2 >= len(dmx_data):
                    pixels.append((0, 0, 0))
                else:
                    ch0 = dmx_data[dmx_addr]
                    ch1 = dmx_data[dmx_addr + 1]
                    ch2 = dmx_data[dmx_addr + 2]
                    
                    if self.channel_order == 'RGB':
                        r, g, b = ch0, ch1, ch2
                    elif self.channel_order == 'RBG':
                        r, g, b = ch0, ch2, ch1  # R, B, G
                    elif self.channel_order == 'GRB':
                        r, g, b = ch1, ch0, ch2  # G, R, B
                    elif self.channel_order == 'GBR':
                        r, g, b = ch1, ch2, ch0  # G, B, R
                    elif self.channel_order == 'BRG':
                        r, g, b = ch2, ch0, ch1  # B, R, G
                    elif self.channel_order == 'BGR':
                        r, g, b = ch2, ch1, ch0  # B, G, R
                    else:
                        # Default to RGB if invalid order
                        r, g, b = ch0, ch1, ch2
                    
                    pixels.append((r, g, b))
            
            self.rl_client.send_pixels(pixels)
            
        except Exception as e:
            print(f"✗ Error processing DMX data: {e}")
    
    def stop(self):
        """Stop the bridge"""
        self.running = False
        if self.receiver:
            self.receiver.stop()
        self.rl_client.disconnect()
        print("Bridge stopped.")


def main():
    parser = argparse.ArgumentParser(
        description='E1.31 (sACN) to RemoteLightServer Bridge',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 60
  
  # RBG channel order
  python bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 60 --channel-order RBG
  
  # Custom DMX start address
  python bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 60 --start-address 10
  
  # Multiple universes (run multiple instances)
  python bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 170
  python bridge_e131.py --server 192.168.1.100 --universe 2 --pixels 170
        """
    )
    
    parser.add_argument('--server', '-s', required=True,
                       help='RemoteLightServer IP address or hostname')
    parser.add_argument('--port', '-p', type=int, default=20002,
                       help='RemoteLightServer port (default: 20002)')
    parser.add_argument('--universe', '-u', type=int, required=True,
                       help='E1.31 universe number (1-63999)')
    parser.add_argument('--pixels', '-n', type=int, required=True,
                       help='Number of pixels/LEDs')
    parser.add_argument('--start-address', '-a', type=int, default=1,
                       help='DMX start address (default: 1)')
    parser.add_argument('--channel-order', '-c', type=str, default='RGB',
                       choices=['RGB', 'RBG', 'GRB', 'GBR', 'BRG', 'BGR'],
                       help='DMX channel order: RGB, RBG, GRB, GBR, BRG, BGR (default: RGB)')
    
    args = parser.parse_args()
    
    if args.universe < 1 or args.universe > 63999:
        print("ERROR: Universe must be between 1 and 63999")
        sys.exit(1)
    
    if args.pixels < 1:
        print("ERROR: Number of pixels must be greater than 0")
        sys.exit(1)
    
    if args.start_address < 1 or args.start_address > 512:
        print("ERROR: Start address must be between 1 and 512")
        sys.exit(1)
    
    bridge = E131Bridge(
        server_host=args.server,
        universe=args.universe,
        pixels=args.pixels,
        start_address=args.start_address,
        port=args.port,
        channel_order=args.channel_order
    )
    
    bridge.start()


if __name__ == '__main__':
    main()

