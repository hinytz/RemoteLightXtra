# E1.31 Bridge

This bridge scripts allow you to send LED data to RemoteLightServer using standard lighting protocols (E1.31/sACN) instead of the custom JSON protocol.

## Features

- **E1.31 (sACN) Support**: Receive DMX data via E1.31 protocol
- **Automatic Conversion**: Converts DMX data to RemoteLightServer JSON format
- **Multi-Universe Support**: Run multiple instances for different universes
- **Configurable**: Customizable DMX start addresses and pixel counts

## Requirements

### Python
- Python 3.6 or higher

### Python Libraries
```bash
pip install -r requirements_bridge.txt
```

Or install individually:
```bash
# For E1.31 bridge
pip install sacn
```

## Usage

### E1.31 Bridge

```bash
python3 bridge_e131.py --server <RASPBERRY_PI_IP> --universe <UNIVERSE> --pixels <NUM_PIXELS>
```

**Example:**
```bash
# Basic usage
python3 bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 60

# Custom DMX start address
python3 bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 60 --start-address 10

# Multiple universes (run in separate terminals)
python3 bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 170
python3 bridge_e131.py --server 192.168.1.100 --universe 2 --pixels 170
```

**Parameters:**
- `--server` / `-s`: RemoteLightServer IP address (required)
- `--port` / `-p`: RemoteLightServer port (default: 20002)
- `--universe` / `-u`: E1.31 universe number 1-63999 (required)
- `--pixels` / `-n`: Number of pixels/LEDs (required)
- `--start-address` / `-a`: DMX start address 1-512 (default: 1)
- `--channel-order` / `-c`: DMX channel order: RGB, RBG, GRB, GBR, BRG, BGR (default: RGB)


## How It Works

1. **Bridge receives DMX data** via E1.31 protocol
2. **Extracts RGB values** from DMX channels (3 channels per pixel: R, G, B)
3. **Converts to RemoteLightServer format**:
   - Converts RGB to Java Color.getRGB() integer format
   - Creates JSON array: `[{"value":16711680,"falpha":0.0}, ...]`
4. **Sends to RemoteLightServer** via TCP on port 20002

## DMX Channel Mapping

Each pixel uses 3 DMX channels. The channel order can be configured using `--channel-order`:

### Supported Channel Orders:
- **RGB** (default): Red, Green, Blue
- **RBG**: Red, Blue, Green
- **GRB**: Green, Red, Blue
- **GBR**: Green, Blue, Red
- **BRG**: Blue, Red, Green
- **BGR**: Blue, Green, Red

### Default (RGB) Mapping:
- **Channel 1**: Red (0-255)
- **Channel 2**: Green (0-255)
- **Channel 3**: Blue (0-255)

**Example with RGB (default):**
- Pixel 1: DMX channels 1 (R), 2 (G), 3 (B)
- Pixel 2: DMX channels 4 (R), 5 (G), 6 (B)
- Pixel 3: DMX channels 7 (R), 8 (G), 9 (B)

**Example with RBG:**
- Pixel 1: DMX channels 1 (R), 2 (B), 3 (G)
- Pixel 2: DMX channels 4 (R), 5 (B), 6 (G)
- Pixel 3: DMX channels 7 (R), 8 (B), 9 (G)

If you want to start at a different DMX address, use `--start-address`:
- `--start-address 10`: Pixel 1 starts at DMX channel 10

## Multi-Universe Setup

For large LED installations, you can use multiple universes:

### E1.31 Example (170 pixels per universe):
```bash
# Terminal 1: Universe 1, pixels 1-170
python3 bridge_e131.py --server 192.168.1.100 --universe 1 --pixels 170

# Terminal 2: Universe 2, pixels 171-340
python3 bridge_e131.py --server 192.168.1.100 --universe 2 --pixels 170

# Terminal 3: Universe 3, pixels 341-510
python3 bridge_e131.py --server 192.168.1.100 --universe 3 --pixels 170
```

### Connection Issues
- **"Connection failed"**: Make sure RemoteLightServer is running and accessible
- Check firewall settings (port 20002 TCP)
- Verify IP address is correct

### No Data Received
- **E1.31**: Check universe number matches sender
- Check firewall settings (E1.31: port 5568 UDP)
- Ensure sender is configured correctly

### Wrong Colors
- Verify DMX start address matches your controller
- Check RGB channel order (some controllers use different orders)
- Ensure pixel count matches your LED strip

### Performance Issues
- Reduce pixel count if experiencing lag
- Check network bandwidth
- Consider using multiple bridges for different universes

## Protocol Details

### E1.31 (sACN)
- **Port**: 5568 (UDP)
- **Universe Range**: 1-63999
- **DMX Channels per Universe**: 512
- **Max Pixels per Universe**: 170 (512 channels / 3 RGB channels)

## Compatibility

Thise bridge should be compatible with (Tested only with LedFX):
- **LedFX** (E1.31 output)
- **QLC+** (E1.31 output)
- **xLights** (E1.31 output)
- **DMXControl** (E1.31 output)

## License

These bridge scripts are provided as-is for use with RemoteLightServer.
They follow the same license as RemoteLightServer (Apache License 2.0).

