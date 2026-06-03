import os
import subprocess
import time
import sys
import socket

def main():
    """
    Kinara - Phantom Bridge Connector

    This script orchestrates the connection between the Phantom Multicam backend
    and the Kinara motion capture engine.

    Architecture:
    1. Phantom Multicam: A Flask server that relays IP camera streams.
    2. Kinara Engine: Processes the streams and outputs motion data via UDP.
    3. UDP Receiver: A utility to display the motion data output.
    """

    print("=" * 60)
    print("   KINARA - PHANTOM BRIDGE CONNECTOR")
    print("=" * 60)

    try:
        phantom_port = input("Enter Phantom Multicam Flask Port [default: 5050]: ").strip() or "5050"
        udp_port = input("Enter Kinara UDP Output Port [default: 7000]: ").strip() or "7000"

        phone_ip = input("Enter your Phone IP (e.g. 192.168.1.100): ").strip()
        if phone_ip:
            # Update phantom-multicam config live
            print(f"Configuring FRONT camera with IP: {phone_ip}")
            config_path = os.path.join("phantom-multicam", "config.py")
            with open(config_path, "r") as f:
                config_content = f.read()

            # Robust replacement for the "front" camera URL in config.py
            import re
            pattern = r'("front":\s*{[^}]*"url":\s*")([^"]*)(")'
            replacement = rf'\1http://{phone_ip}:8080/video\3'
            new_config = re.sub(pattern, replacement, config_content, flags=re.DOTALL)

            with open(config_path, "w") as f:
                f.write(new_config)

    except (EOFError, KeyboardInterrupt):
        print("\nAborted.")
        return

    # 1. Start Phantom Multicam
    print(f"\n[1/3] Starting Phantom Multicam on port {phantom_port}...")
    phantom_env = os.environ.copy()
    phantom_env["PHANTOM_PORT"] = phantom_port

    try:
        phantom_proc = subprocess.Popen(
            [sys.executable, "main.py"],
            cwd="phantom-multicam",
            env=phantom_env
        )
    except Exception as e:
        print(f"Error starting Phantom Multicam: {e}")
        return

    time.sleep(2) # Give it a moment to start

    # Check if process is still running
    if phantom_proc.poll() is not None:
        print("Phantom Multicam failed to start. Check dependencies (opencv-python, flask, flask-cors).")
        return

    # 2. [Skipped] UDP Receiver is now integrated into Phantom Multicam WebSocket relay

    # 3. Start Kinara
    print(f"[3/3] Starting Kinara Engine...")

    # We can pass the source directly via CLI now
    kinara_source = f"FRONT=http://localhost:{phantom_port}/stream/front"

    try:
        kinara_proc = subprocess.Popen(
            [
                sys.executable, "main.py",
                "--source", kinara_source,
                "--osc-enabled",
                "--osc-port", udp_port,
                "--no-preview" # Run headless as it's a bridge
            ],
            cwd="Kinara"
        )
    except Exception as e:
        print(f"Error starting Kinara: {e}")
        phantom_proc.terminate()
        return

    print("\n" + "=" * 60)
    print("   BRIDGE CONNECTED AND LIVE")
    print("=" * 60)
    # Try to find local IP for better guidance
    local_ip = "localhost"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    print(f"1. Backend URL for Frontend: http://{local_ip}:{phantom_port}")
    print(f"2. Kinara Motion Data (UDP): {local_ip}:{udp_port}")
    print(f"3. Kinara Motion Data (WS):  ws://{local_ip}:{phantom_port}/motion")
    print("\nTO CONNECT FRONTEND (kinara-conect):")
    print(f" - Open kinara-conect, go to 'Setup'")
    print(f" - Enter Backend URL: http://{local_ip}:{phantom_port}")
    print("\nTO START FRONTEND:")
    print(" - cd kinara-conect")
    print(" - npm install && npm run dev")
    print("=" * 60)
    print("\nPress Ctrl+C in this terminal to shut down all components.")

    try:
        while True:
            time.sleep(2)
            if phantom_proc.poll() is not None:
                print("\n[!] Phantom Multicam process terminated.")
                break
            if kinara_proc.poll() is not None:
                print("\n[!] Kinara Engine process terminated.")
                break
    except KeyboardInterrupt:
        print("\nShutting down all components...")
    finally:
        # Graceful shutdown
        for proc in [phantom_proc, kinara_proc]:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
        print("Done.")

if __name__ == "__main__":
    main()
