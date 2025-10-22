import time
from datetime import datetime, timedelta
import threading
import random
from collections import deque
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.console import Console

simulated_time = datetime.now()
real_time_rate = 1.0
time_condition = threading.Condition()

# polling
polling_interval = 10.0 # seconds
query_horizon = 20.0 # seconds

# Log storage for each thread
time_tracker_state = {}  # Current state instead of logs
monitor_logs = deque(maxlen=15)
time_updater_logs = deque(maxlen=15)
logs_lock = threading.Lock()

def add_log(log_deque, message):
    """Thread-safe function to add a log message to a deque."""
    with logs_lock:
        log_deque.append(message)

def keep_track_of_simulated_time():
    global simulated_time
    while True:
        with time_condition:
            while real_time_rate <= 0:
                time_condition.wait()

            rate = real_time_rate
            timeout = 1.0 / rate if rate > 0 else None
            notified = time_condition.wait(timeout=timeout)

            if notified:
                continue

            simulated_time += timedelta(seconds=1)
            time_condition.notify_all()

def update_time_tracker_state():
    """Update the time tracker state every real second."""
    global simulated_time, real_time_rate
    while True:
        with logs_lock:
            time_tracker_state.update({
                'simulated_time': simulated_time,
                'real_time_rate': real_time_rate,
                'real_time': datetime.now()
            })
        time.sleep(1)  # Update every real second

def update_real_time_rate(new_real_time_rate: float):
    global real_time_rate
    with time_condition:
        real_time_rate = new_real_time_rate
        time_condition.notify_all()  # Wake up the time tracker thread
        # print(f"Real time rate updated to: {real_time_rate}")

def update_simulated_time(new_simulated_time: datetime):
    global simulated_time
    with time_condition:
        simulated_time = new_simulated_time
        add_log(time_updater_logs, "=" * 50)
        add_log(time_updater_logs, f"SIMULATED TIME UPDATED")
        add_log(time_updater_logs, f"{simulated_time}")
        add_log(time_updater_logs, "=" * 50)
        time_condition.notify_all()

def update_times():
    # simulate a real time rate update every second and a simulated time update every 20 seconds

    # March 31 2020 00:00:00
    update_simulated_time(datetime(2020, 3, 31, 0, 0, 0))
    i = 20
    while True:
        i -= 1
        if i <= 0:
            break
        time.sleep(1)
        update_real_time_rate(random.uniform(0.9, 1.1))
    
    # April 1 2020 14:00:00
    update_simulated_time(datetime(2020, 4, 1, 14, 0, 0))
    i = 20
    while True:
        i -= 1
        if i <= 0:
            break
        time.sleep(1)
        update_real_time_rate(random.uniform(0.0, 0.1))

    # July 12 2023 10:00:00
    update_simulated_time(datetime(2023, 7, 12, 10, 0, 0))
    i = 20
    while True:
        i -= 1
        if i <= 0:
            break
        time.sleep(1)
        update_real_time_rate(random.uniform(2.9, 3.1))

    # now
    update_simulated_time(datetime.now())
    i = 20
    while True:
        i -= 1
        if i <= 0:
            break
        time.sleep(1)
        update_real_time_rate(random.uniform(0.9, 1.1))

def monitor():
    global simulated_time
    global real_time_rate

    interval_delta = timedelta(seconds=polling_interval)
    horizon_delta = timedelta(seconds=query_horizon)

    next_poll_simulated_time = simulated_time

    while True:
        with time_condition:
            while simulated_time < next_poll_simulated_time:
                if simulated_time + interval_delta < next_poll_simulated_time:
                    next_poll_simulated_time = simulated_time
                    break
                time_condition.wait()
            if simulated_time < next_poll_simulated_time:
                continue
            latest_simulated_time = simulated_time

        real_time_now = datetime.now()

        current_start = latest_simulated_time + horizon_delta
        current_end = current_start + interval_delta

        add_log(monitor_logs, "")
        add_log(monitor_logs, "[Monitor]")
        add_log(monitor_logs, f"  Real now      : {real_time_now:%Y-%m-%d %H:%M:%S}")
        add_log(monitor_logs, f"  Simulated now : {latest_simulated_time:%Y-%m-%d %H:%M:%S}")
        add_log(monitor_logs, f"  Window start  : {current_start:%Y-%m-%d %H:%M:%S}")
        add_log(monitor_logs, f"  Window end    : {current_end:%Y-%m-%d %H:%M:%S}")

        next_poll_simulated_time = latest_simulated_time + interval_delta

        # mock query the database
        time.sleep(random.uniform(0, 0.1))

def create_layout():
    """Create a layout with 3 side-by-side panels for each thread."""
    # Get logs safely
    with logs_lock:
        # Time tracker shows current state
        if time_tracker_state:
            time_tracker_content = (
                "\n"
                "[Time Tracker]\n"
                f"  Simulated time : {time_tracker_state['simulated_time']:%Y-%m-%d %H:%M:%S}\n"
                f"  Real time rate : {time_tracker_state['real_time_rate']:.2f}\n"
                f"  Real time      : {time_tracker_state['real_time']:%Y-%m-%d %H:%M:%S}\n"
            )
            time_tracker_lines = 5  # Fixed number of lines for current state display
        else:
            time_tracker_content = "Waiting for data..."
            time_tracker_lines = 1
            
        monitor_content = "\n".join(list(monitor_logs)) if monitor_logs else "Waiting for logs..."
        time_updater_content = "\n".join(list(time_updater_logs)) if time_updater_logs else "Waiting for logs..."
    
    # Calculate the height needed (max lines across all panels + padding for borders)
    max_lines = max(
        time_tracker_lines,
        len(monitor_logs) if monitor_logs else 1,
        len(time_updater_logs) if time_updater_logs else 1
    )
    panel_height = max_lines + 2  # +2 for top and bottom borders
    
    # Create panels with fixed height
    time_tracker_panel = Panel(
        time_tracker_content, 
        title="[bold cyan]Time Tracker[/bold cyan]", 
        border_style="cyan",
        height=panel_height
    )
    monitor_panel = Panel(
        monitor_content, 
        title="[bold green]Monitor[/bold green]", 
        border_style="green",
        height=panel_height
    )
    time_updater_panel = Panel(
        time_updater_content, 
        title="[bold yellow]Time Updater[/bold yellow]", 
        border_style="yellow",
        height=panel_height
    )
    
    # Create layout with fixed size
    layout = Layout()
    layout.split_row(
        Layout(time_tracker_panel, name="time_tracker"),
        Layout(monitor_panel, name="monitor"),
        Layout(time_updater_panel, name="time_updater")
    )
    layout.size = panel_height
    
    return layout

def main():
    # create a thread to keep track of the simulated time
    threading.Thread(target=keep_track_of_simulated_time, daemon=True).start()

    # create a thread to update the time tracker state every real second
    threading.Thread(target=update_time_tracker_state, daemon=True).start()

    # create a thread to monitor the simulated time
    threading.Thread(target=monitor, daemon=True).start()

    # create a thread to update the times
    threading.Thread(target=update_times, daemon=True).start()

    # Start the live display
    console = Console()
    with Live(create_layout(), console=console, refresh_per_second=4) as live:
        try:
            while True:
                time.sleep(0.25)  # Update 4 times per second
                live.update(create_layout())
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()