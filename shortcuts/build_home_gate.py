"""Generate HomeGate.shortcut (unsigned). Sign on a Mac before importing:

    shortcuts sign --mode anyone --input HomeGate.shortcut --output HomeGate-signed.shortcut

Logic: if the phone is within RADIUS_M of home and it's not one of the break slots,
go to the Home Screen. Uses only whole-number constants so the device's decimal
separator (comma vs dot) can't break the formula.
"""
import plistlib
import uuid
from pathlib import Path

HOME_LAT, HOME_LON = 46.74165, 23.51675
M_PER_DEG_LAT, M_PER_DEG_LON = 111166, 76422          # at this latitude
RADIUS_M = 250
BREAKS = [(1100, 1114), (1230, 1244), (1730, 1744), (2000, 2014)]  # HHmm, inclusive

OBJ = "￼"  # placeholder Shortcuts uses for an inline variable
LT, LE, GT, GE, EQ = 0, 1, 2, 3, 4  # WFCondition codes


def uid():
    return str(uuid.uuid4()).upper()


def out(u, name):
    return {"Type": "ActionOutput", "OutputUUID": u, "OutputName": name}


def attach(a):
    return {"Value": a, "WFSerializationType": "WFTextTokenAttachment"}


def tokens(template, refs):
    """template uses OBJ for each variable; refs are attachments in order."""
    ranges, pos = {}, 0
    it = iter(refs)
    for i, ch in enumerate(template):
        if ch == OBJ:
            ranges[f"{{{i}, 1}}"] = next(it)
    return {"Value": {"string": template, "attachmentsByRange": ranges},
            "WFSerializationType": "WFTextTokenString"}


def act(ident, **params):
    return {"WFWorkflowActionIdentifier": f"is.workflow.actions.{ident}",
            "WFWorkflowActionParameters": params}


def var(name):
    return {"Type": "Variable", "VariableName": name}


def cond_input(a):
    return {"Type": "Variable", "Variable": attach(a)}


actions = []
L, LA, LO, D, DT, F, N, Z, ONE = (uid() for _ in range(9))

actions += [
    act("getcurrentlocation", UUID=L),
    act("properties.locations", WFContentItemPropertyName="Latitude",
        WFInput=attach(out(L, "Current Location")), UUID=LA),
    act("properties.locations", WFContentItemPropertyName="Longitude",
        WFInput=attach(out(L, "Current Location")), UUID=LO),
]

c_lat = round(HOME_LAT * M_PER_DEG_LAT)
c_lon = round(HOME_LON * M_PER_DEG_LON)
dy = f"({OBJ}*{M_PER_DEG_LAT}-{c_lat})"
dx = f"({OBJ}*{M_PER_DEG_LON}-{c_lon})"
expr = f"{dy}*{dy}+{dx}*{dx}"   # squared distance in m^2
lat_a, lon_a = out(LA, "Latitude"), out(LO, "Longitude")
actions.append(act("calculateexpression", Input=tokens(expr, [lat_a, lat_a, lon_a, lon_a]),
                   UUID=D))

actions += [
    act("date", WFDateActionMode="Current Date", UUID=DT),
    act("format.date", WFDateFormatStyle="Custom", WFDateFormat="HHmm",
        WFDate=tokens(OBJ, [out(DT, "Date")]), UUID=F),
    act("detect.number", WFInput=attach(out(F, "Formatted Date")), UUID=N),
    act("setvariable", WFVariableName="now", WFInput=attach(out(N, "Numbers"))),
    act("number", WFNumberActionNumber=0, UUID=Z),
    act("setvariable", WFVariableName="brk", WFInput=attach(out(Z, "Number"))),
]


def if_start(g, input_attach, cond, number):
    return act("conditional", WFControlFlowMode=0, GroupingIdentifier=g,
               WFCondition=cond, WFInput=cond_input(input_attach), WFNumberValue=number)


def if_else(g):
    return act("conditional", WFControlFlowMode=1, GroupingIdentifier=g)


def if_end(g):
    return act("conditional", WFControlFlowMode=2, GroupingIdentifier=g, UUID=uid())


# brk = 1 if now is inside any break slot
for start, end in BREAKS:
    g1, g2, one, txt = uid(), uid(), uid(), uid()
    ends = end + 1  # 1114 -> 1115 (slots never end on :59)
    actions += [
        if_start(g1, var("now"), GE, start),
        if_start(g2, var("now"), LE, end),
        act("number", WFNumberActionNumber=1, UUID=one),
        act("setvariable", WFVariableName="brk", WFInput=attach(out(one, "Number"))),
        act("gettext", WFTextActionText=tokens(f"{ends // 100:02d}:{ends % 100:02d}", []),
            UUID=txt),
        act("setvariable", WFVariableName="until", WFInput=attach(out(txt, "Text"))),
        if_end(g2),
        if_end(g1),
    ]

# within radius and not on a break -> Home Screen
g_home, g_brk = uid(), uid()
actions += [
    if_start(g_home, out(D, "Calculation Result"), LT, RADIUS_M * RADIUS_M),
    if_start(g_brk, var("brk"), EQ, 0),
    act("returntohomescreen"),
    if_else(g_brk),
    act("notification", WFNotificationActionTitle="Break",
        WFNotificationActionBody=tokens(f"Instagram allowed until {OBJ}. You'll be sent out then.",
                                        [var("until")])),
    if_end(g_brk),
    if_end(g_home),
]

workflow = {
    "WFWorkflowActions": actions,
    "WFWorkflowClientVersion": "2302.0.4",
    "WFWorkflowMinimumClientVersion": 900,
    "WFWorkflowMinimumClientVersionString": "900",
    "WFWorkflowIcon": {"WFWorkflowIconGlyphNumber": 59511,
                       "WFWorkflowIconStartColor": 4282601983},
    "WFWorkflowImportQuestions": [],
    "WFWorkflowInputContentItemClasses": [],
    "WFWorkflowOutputContentItemClasses": [],
    "WFWorkflowTypes": [],
    "WFWorkflowHasShortcutInputVariables": False,
    "WFQuickActionSurfaces": [],
}

dest = Path(__file__).with_name("HomeGate.shortcut")
dest.write_bytes(plistlib.dumps(workflow, fmt=plistlib.FMT_BINARY))
print(f"wrote {dest} ({len(actions)} actions)")
