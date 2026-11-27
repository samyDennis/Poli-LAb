# Home Gate shortcut

`HomeGate.shortcut` sends you to the Home Screen when you're within 250 m of home,
except during breaks: 11:00-11:15, 12:30-12:45, 17:30-17:45, 20:00-20:15.
Change the constants at the top of `build_home_gate.py` and run it to regenerate.

On the Mac:
    shortcuts sign --mode anyone --input shortcuts/HomeGate.shortcut --output shortcuts/HomeGate-signed.shortcut
    open shortcuts/HomeGate-signed.shortcut      # then "Add Shortcut"; it syncs to the iPhone via iCloud

Automations (Shortcuts > Automation, Run Immediately, can't be imported):
- App: Instagram is opened -> Run Home Gate
- Time of Day 11:15, 12:45, 17:45, 20:15 -> Run Home Gate (kicks you out when a break ends)
- Location: Arrive at home -> Run Home Gate (kicks you out if you walk home mid-scroll)
