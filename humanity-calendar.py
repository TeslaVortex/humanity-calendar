import tkinter as tk
from datetime import date, datetime, timezone, time
import math
import sys
import json
import os
from tkinter import colorchooser
import requests
from icalendar import Calendar
import subprocess

# Month names for the Humanities Real Calendar (13 months of 28 days each)
MONTHS = {
    1: "April",
    2: "May",
    3: "June",
    4: "Sol",
    5: "July",
    6: "August",
    7: "September",
    8: "October",
    9: "November",
    10: "December",
    11: "January",
    12: "February",
    13: "March"
}

# Moon phase emojis (8 primary phases)
MOON_EMOJIS = ["🌑", "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘"]
MOON_NAMES = [
    "New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous",
    "Full Moon", "Waning Gibbous", "Last Quarter", "Waning Crescent"
]

# Constants for moon phase calculation
SYNODIC_MONTH = 29.530588853  # Average length of a lunar cycle in days
EPOCH_NEW_MOON_JD = 2451550.1  # JD for a known new moon (2000-01-06 approx)

# Default settings
DEFAULT_SETTINGS = {
    "theme": "dark",
    "bg_color": "black",
    "fg_color": "white",
    "font_family": "Helvetica",
    "font_size": 18,
    "accent_color": "white",
    "calendar_url": "",
    "enable_lunar_notifications": False,
    "reminder_time": "",
    "reminder_message": "",
    "historical_date": "",
    "enable_weather": False,
    "weather_api_key": "",
    "weather_location": ""
}
SETTINGS_FILE = os.path.expanduser("~/.humanity_calendar_settings.json")
settings = {}
pulse_id = None
tooltip_text = ""
previous_phase = None

def load_settings():
    global settings
    try:
        with open(SETTINGS_FILE, 'r') as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = DEFAULT_SETTINGS.copy()
    for key, val in DEFAULT_SETTINGS.items():
        if key not in settings:
            settings[key] = val

def save_settings():
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(settings, f, indent=4)

def apply_theme():
    if settings["theme"] == "dark":
        root.configure(bg='black')
        label.configure(bg='black', fg='white')
    elif settings["theme"] == "light":
        root.configure(bg='white')
        label.configure(bg='white', fg='black')
    else:
        root.configure(bg=settings["bg_color"])
        label.configure(bg=settings["bg_color"], fg=settings["fg_color"])
    label.configure(font=(settings["font_family"], settings["font_size"], "bold"))

def pulse():
    global pulse_id
    theme = settings["theme"]
    current_bg = label.cget("bg")
    if theme == "dark":
        if current_bg == 'black':
            new_bg = '#404040'
        else:
            new_bg = 'black'
        label.configure(bg=new_bg)
    elif theme == "light":
        if current_bg == 'white':
            new_bg = '#e0e0e0'
        else:
            new_bg = 'white'
        label.configure(bg=new_bg)
    pulse_id = root.after(600, pulse)

def open_settings():
    settings_win = tk.Toplevel(root)
    settings_win.transient(root)
    settings_win.grab_set()
    settings_win.title("Settings")
    settings_win.geometry("300x400")
    theme_var = tk.StringVar(value=settings["theme"])
    def on_theme_change():
        settings["theme"] = theme_var.get()
        apply_theme()
        root.update()
    tk.Label(settings_win, text="Theme:").pack()
    tk.Radiobutton(settings_win, text="Dark", variable=theme_var, value="dark", command=on_theme_change).pack()
    tk.Radiobutton(settings_win, text="Light", variable=theme_var, value="light", command=on_theme_change).pack()
    tk.Radiobutton(settings_win, text="Custom", variable=theme_var, value="custom", command=on_theme_change).pack()
    def pick_bg():
        color = colorchooser.askcolor(title="Choose background color")[1]
        if color:
            settings["bg_color"] = color
            theme_var.set("custom")

    def pick_fg():
        color = colorchooser.askcolor(title="Choose text color")[1]
        if color:
            settings["fg_color"] = color
            theme_var.set("custom")
    tk.Button(settings_win, text="Pick BG Color", command=pick_bg).pack()
    tk.Button(settings_win, text="Pick FG Color", command=pick_fg).pack()
    size_var = tk.IntVar(value=settings["font_size"])
    tk.Label(settings_win, text="Font Size:").pack()
    tk.Scale(settings_win, from_=12, to=24, orient=tk.HORIZONTAL, variable=size_var, command=lambda val: on_font_change(val)).pack()

    def on_font_change(val):
        settings["font_size"] = int(float(val))
        apply_theme()
        root.update()

    tk.Label(settings_win, text="Calendar URL (ICS):").pack()
    calendar_url_var = tk.StringVar(value=settings["calendar_url"])
    tk.Entry(settings_win, textvariable=calendar_url_var, width=50).pack()

    enable_lunar_var = tk.BooleanVar(value=settings["enable_lunar_notifications"])
    tk.Checkbutton(settings_win, text="Enable lunar phase notifications", variable=enable_lunar_var).pack()

    tk.Label(settings_win, text="Reminder Time (HH:MM):").pack()
    reminder_time_var = tk.StringVar(value=settings["reminder_time"])
    tk.Entry(settings_win, textvariable=reminder_time_var).pack()

    tk.Label(settings_win, text="Reminder Message:").pack()
    reminder_message_var = tk.StringVar(value=settings["reminder_message"])
    tk.Entry(settings_win, textvariable=reminder_message_var).pack()

    tk.Label(settings_win, text="Historical Date (YYYY-MM-DD):").pack()
    historical_date_var = tk.StringVar(value=settings["historical_date"])
    tk.Entry(settings_win, textvariable=historical_date_var).pack()

    tk.Label(settings_win, text="Weather Settings").pack()
    enable_weather_var = tk.BooleanVar(value=settings["enable_weather"])
    tk.Checkbutton(settings_win, text="Enable Weather Overlay", variable=enable_weather_var).pack()
    tk.Label(settings_win, text="OpenWeatherMap API Key:").pack()
    weather_api_key_var = tk.StringVar(value=settings["weather_api_key"])
    tk.Entry(settings_win, textvariable=weather_api_key_var, show="*").pack()
    tk.Label(settings_win, text="Location (City Name):").pack()
    weather_location_var = tk.StringVar(value=settings["weather_location"])
    tk.Entry(settings_win, textvariable=weather_location_var).pack()

    def save_and_apply():
        settings["theme"] = theme_var.get()
        settings["font_size"] = size_var.get()
        settings["calendar_url"] = calendar_url_var.get()
        settings["enable_lunar_notifications"] = enable_lunar_var.get()
        settings["reminder_time"] = reminder_time_var.get()
        settings["reminder_message"] = reminder_message_var.get()
        settings["historical_date"] = historical_date_var.get()
        settings["enable_weather"] = enable_weather_var.get()
        settings["weather_api_key"] = weather_api_key_var.get()
        settings["weather_location"] = weather_location_var.get()
        save_settings()
        settings_win.grab_release()
        apply_theme()
        root.update()
        update_display()
        settings_win.destroy()
    tk.Button(settings_win, text="Save", command=save_and_apply).pack()

def julian_date(dt_utc):
    return dt_utc.timestamp() / 86400.0 + 2440587.5

def get_moon_phase(target_date=None):
    if target_date:
        dt = datetime.combine(target_date, time(12, 0, 0), timezone.utc)
    else:
        dt = datetime.now(timezone.utc)
    age = (julian_date(dt) - EPOCH_NEW_MOON_JD) % SYNODIC_MONTH
    phase_fraction = age / SYNODIC_MONTH
    illum = 0.5 * (1 - math.cos(2 * math.pi * phase_fraction))
    index = int(phase_fraction * 8 + 0.5) % 8
    emoji = MOON_EMOJIS[index]
    name = MOON_NAMES[index]
    percent = illum * 100
    return emoji, name, percent

def get_real_calendar_info(target_date=None):
    today = target_date if target_date else date.today()
    year = today.year
    
    april_1_this_year = date(year, 4, 1)
    
    if today >= april_1_this_year:
        real_year = year
        new_year_date = april_1_this_year
    else:
        real_year = year - 1
        new_year_date = date(real_year, 4, 1)
    
    days_since_new_year = (today - new_year_date).days
    
    if days_since_new_year >= 364:
        extra_day_num = days_since_new_year - 363
        if extra_day_num == 1:
            special = "Year Day Holiday!"
        elif extra_day_num == 2:
            special = "Leap Year Day Holiday!"
        else:
            special = f"Extra Day {extra_day_num}!"
        return f"{special}\nReal Year: {real_year}\nHumanities Real Calendar", None
    else:
        real_doy = days_since_new_year + 1
        month_num = (real_doy - 1) // 28 + 1
        day_of_month = (real_doy - 1) % 28 + 1
        month_name = MONTHS[month_num]
        return f"Day {day_of_month} of {month_name}\n({month_num}th Lunar Cycle)\nReal Year: {real_year}", (month_num, day_of_month)

def get_weather():
    if not settings["enable_weather"] or not settings["weather_api_key"] or not settings["weather_location"]:
        return ""
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={settings['weather_location']}&appid={settings['weather_api_key']}&units=metric"
        response = requests.get(url)
        data = response.json()
        if response.status_code == 200:
            temp = data["main"]["temp"]
            description = data["weather"][0]["description"].capitalize()
            return f"{description} {temp}°C"
        else:
            return ""
    except:
        return ""

def get_today_events():
    if not settings["calendar_url"]:
        return []
    try:
        response = requests.get(settings["calendar_url"])
        response.raise_for_status()
        cal = Calendar.from_ical(response.text)
        today = date.today()
        events = []
        for component in cal.walk():
            if component.name == "VEVENT":
                start = component.get('dtstart')
                if start:
                    start_dt = start.dt
                    if hasattr(start_dt, 'date'):
                        event_date = start_dt.date()
                    else:
                        event_date = start_dt
                    if event_date == today:
                        summary = component.get('summary', 'Event')
                        events.append(str(summary))
        return events
    except Exception as e:
        print(f"Error fetching events: {e}")
        return []

def update_display():
    target_date = None
    if settings["historical_date"]:
        try:
            target_date = date.fromisoformat(settings["historical_date"])
        except ValueError:
            pass
    calendar_text, extra = get_real_calendar_info(target_date)
    moon_emoji, moon_name, moon_percent = get_moon_phase(target_date)
    
    global previous_phase
    if settings["enable_lunar_notifications"]:
        current_phase = moon_name
        if previous_phase and previous_phase != current_phase and current_phase in ["New Moon", "Full Moon", "First Quarter", "Last Quarter"]:
            notify("Lunar Phase", f"{moon_emoji} {moon_name}")
        previous_phase = current_phase
    
    current_time = datetime.now().strftime("%H:%M")
    if settings["reminder_time"] and current_time == settings["reminder_time"] and settings["reminder_message"]:
        notify("Reminder", settings["reminder_message"])
    
    tooltip_text = f"Gregorian: {target_date.strftime('%A, %B %d, %Y') if target_date else date.today().strftime('%A, %B %d, %Y')}\nMoon: {moon_emoji} {moon_name} ({moon_percent:.1f}% illuminated)"
    
    events = get_today_events()
    
    weather = get_weather()
    
    full_text = f"{calendar_text}\n{moon_emoji} {moon_name} ({moon_percent:.1f}%)" 
    if extra:
        full_text += f"\n{extra}"
    if events:
        full_text += "\nEvents: " + ", ".join(events)
    if weather:
        full_text += f"\n{weather}"
    
    full_text = (
        "Humanities Real Calendar\n"
        "══════════════════\n"
        f"{full_text}\n\n"
        "13 × 28-day Lunar Cycles\n"
        "+ Year Day Holiday"
    )
    
    if events:
        full_text += f"\n\nEvents:\n" + "\n".join(f"- {event}" for event in events)
    
    label.config(text=full_text)
    
    global pulse_id
    if extra is None:
        if pulse_id is None:
            pulse_id = root.after(0, pulse)
    else:
        if pulse_id is not None:
            root.after_cancel(pulse_id)
            pulse_id = None
            apply_theme()
    
    if target_date is None:
        root.after(3600000, update_display)  # Update every hour (moon phase changes slowly)

# Create the widget window
root = tk.Tk()
root.title("Humanities Real Calendar Widget")
load_settings()
root.attributes('-topmost', True)      # Stay on top
root.attributes('-alpha', 0.95)        # Slight transparency
root.overrideredirect(False)           # Enable window borders for controls

# Label with text
label = tk.Label(
    root,
    text="",
    justify='center',
    padx=20,
    pady=20
)
label.pack()

apply_theme()

tooltip_label = tk.Label(root, text="", bg="lightyellow", fg="black", font=("Helvetica", 10), relief="solid", borderwidth=1)
tooltip_label.place_forget()

def show_tooltip(event):
    tooltip_label.config(text=tooltip_text)
    x = event.x_root - root.winfo_rootx() + 10
    y = event.y_root - root.winfo_rooty() + 20
    tooltip_label.place(x=x, y=y)

def hide_tooltip(event):
    tooltip_label.place_forget()

def notify(title, message):
    try:
        subprocess.run(["notify-send", title, message], check=True)
    except Exception as e:
        print(f"Notification failed: {e}")

def get_current_month_year():
    today = date.today()
    real_year = today.year
    april_1 = date(real_year, 4, 1)
    if today < april_1:
        real_year -= 1
        april_1 = date(real_year, 4, 1)
    days_since = (today - april_1).days
    real_doy = days_since + 1
    month_num = (real_doy - 1) // 28 + 1
    day_of_month = (real_doy - 1) % 28 + 1
    return month_num, real_year, day_of_month

def open_calendar_view():
    current_month, current_year, current_day = get_current_month_year()
    cal_win = tk.Toplevel(root)
    cal_win.title("Humanities Calendar View")
    title_label = tk.Label(cal_win, text="", font=("Helvetica", 16, "bold"))
    title_label.pack(pady=10)
    button_frame = tk.Frame(cal_win)
    button_frame.pack()
    prev_button = tk.Button(button_frame, text="< Prev", command=lambda: change_month(-1))
    prev_button.pack(side=tk.LEFT, padx=10)
    next_button = tk.Button(button_frame, text="Next >", command=lambda: change_month(1))
    next_button.pack(side=tk.RIGHT, padx=10)
    grid_frame = tk.Frame(cal_win)
    grid_frame.pack(pady=10)
    def update_calendar():
        month_name = MONTHS[current_month]
        title_label.config(text=f"{month_name} {current_year}")
        # Clear grid
        for widget in grid_frame.winfo_children():
            widget.destroy()
        # Days 1 to 28
        for day in range(1, 29):
            row = (day - 1) // 7
            col = (day - 1) % 7
            bg_color = "red" if (day == current_day and current_month == get_current_month_year()[0] and current_year == get_current_month_year()[1]) else "white"
            fg_color = "white" if bg_color == "red" else "black"
            day_label = tk.Label(grid_frame, text=str(day), width=4, height=2, bg=bg_color, fg=fg_color, relief="raised", borderwidth=1)
            day_label.grid(row=row, column=col, padx=1, pady=1)
    def change_month(delta):
        nonlocal current_month, current_year
        current_month += delta
        if current_month < 1:
            current_month = 13
            current_year -= 1
        elif current_month > 13:
            current_month = 1
            current_year += 1
        update_calendar()
    update_calendar()

# Context menu
menu = tk.Menu(root, tearoff=0)
menu.add_command(label="Settings", command=open_settings)
menu.add_command(label="Calendar View", command=open_calendar_view)
menu.add_separator()
menu.add_command(label="Quit", command=root.destroy)

def show_menu(event):
    menu.post(event.x_root, event.y_root)

label.bind("<Enter>", show_tooltip)
label.bind("<Leave>", hide_tooltip)

root.bind("<ButtonPress-3>", show_menu)

# Initial update
update_display()

# Position in top-right corner (adjust as needed)
root.update_idletasks()
screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()
widget_width = root.winfo_width()
widget_height = root.winfo_height()
root.geometry(f"+{screen_width - widget_width - 50}+{50}")

root.mainloop()
