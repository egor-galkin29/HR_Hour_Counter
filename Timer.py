from datetime import datetime, timezone

start_time: datetime | None = None

print("Command: 'start', 'stop', 'status', 'exit'")

while True:
    command = input("Enter command: ").strip().lower()

    if command == "start":
        if start_time is not None:
            print("timer is already running")
            continue 
        start_time = datetime.now(timezone.utc)
        print(f"Started at {start_time} UTC")
    elif command == "stop" or command == "status":
        if start_time is None:
            print("Timer is not running. Enter 'start'.")
            continue

        end_time = datetime.now(timezone.utc)
        elapsed = end_time - start_time
        total_minutes = int(elapsed.total_seconds() // 60)
        hours, minuts = divmod(total_minutes, 60)
        print(f"Worked {hours}h and {minuts}m")
        if command == "stop":
            start_time = None
    
    elif command == "exit":
        break

    else:
        print("Wrong command, try again")
    