import socket
import json
import argparse

def main():
    parser = argparse.ArgumentParser(description="UDP Receiver for Kinara Motion Data")
    parser.add_argument("--port", type=int, default=7000, help="UDP port to listen on")
    parser.add_argument("--ip", type=str, default="127.0.0.1", help="IP address to bind to")
    args = parser.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.ip, args.port))

    print(f"Listening for Kinara motion data on {args.ip}:{args.port}...")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            data, addr = sock.recvfrom(65535)
            try:
                packet = json.loads(data.decode('utf-8'))
                frame = packet.get("frame")
                count = packet.get("count")
                print(f"Received frame {frame} with {count} person(s) from {addr}")
                # You can add more detailed printing here if needed
                # print(json.dumps(packet, indent=2))
            except Exception as e:
                print(f"Error decoding packet: {e}")
    except KeyboardInterrupt:
        print("\nStopping UDP receiver.")
    finally:
        sock.close()

if __name__ == "__main__":
    main()
