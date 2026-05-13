import os
import subprocess
import time
import sys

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

    # 2. Start UDP Receiver
    print(f"[2/3] Starting UDP Receiver on port {udp_port}...")
    try:
        receiver_proc = subprocess.Popen(
            [sys.executable, "udp_receiver.py", "--port", udp_port]
        )
    except Exception as e:
        print(f"Error starting UDP Receiver: {e}")
        phantom_proc.terminate()
        return

    # 3. Start Kinara
    print(f"[3/3] Starting Kinara Engine...")
    print("\n" + "!" * 60)
    print("ACTION REQUIRED in Kinara terminal:")
    print("1. Select '3. Network Stream' in the input source menu.")
    print(f"2. Enter stream URL: http://localhost:{phantom_port}/stream/front")
    print("!" * 60 + "\n")

    try:
        kinara_proc = subprocess.Popen(
            [sys.executable, "main.py", "--udp-port", udp_port],
            cwd="Kinara/Kinara_Unreal"
        )
    except Exception as e:
        print(f"Error starting Kinara: {e}")
        phantom_proc.terminate()
        receiver_proc.terminate()
        return

    print("\nBridge connected. Press Ctrl+C in this terminal to shut down all components.")

    try:
        while True:
            time.sleep(2)
            if phantom_proc.poll() is not None:
                print("\n[!] Phantom Multicam process terminated.")
                break
            if kinara_proc.poll() is not None:
                print("\n[!] Kinara Engine process terminated.")
                break
            if receiver_proc.poll() is not None:
                print("\n[!] UDP Receiver process terminated.")
                break
    except KeyboardInterrupt:
        print("\nShutting down all components...")
    finally:
        # Graceful shutdown
        for proc in [phantom_proc, kinara_proc, receiver_proc]:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
        print("Done.")

if __name__ == "__main__":
    main()
