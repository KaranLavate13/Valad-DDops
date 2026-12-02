from datetime import datetime, timezone
import json
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

PHASES = [
    "Scope & Spec",
    "Yard & Contracting",
    "Pre-Dock Spares",
    "Repair Sprint",
    "Undocking & Closeout",
]

BOARD_COLUMNS = ["New", "Pending Approval", "In Progress", "Blocked", "Completed"]
SCOPE_STATES = ["Draft", "Technical Review", "Approved", "Issued", "Returned"]
AWARD_STATES = ["Proposed", "Approved", "Awarded"]
EXEC_STATES = ["Planned", "Released", "In Progress", "Reported Complete", "Accepted", "Rework"]
VO_STATES = ["Raised", "Priced", "Reviewed", "Approved", "Rejected", "Instructed", "Reconciled"]

ROLES = {
    "superintendent": "Superintendent",
    "project_engineer": "Customer Project Engineer",
    "master_ship_staff": "Master & Ship Staff",
    "procurement": "Procurement",
    "budget_holder": "Budget Holder",
    "finance": "Finance",
    "shipyard_contractor": "Shipyard & Contractors",
    "surveyor_witness": "Surveyor / Witness",
    "administrator_auditor": "Administrator & Auditor",
}

RESPONSIBILITIES = [
    {
        "step": "01",
        "lead": "Superintendent",
        "roles": ["superintendent", "administrator_auditor"],
        "phase": "Scope & Spec",
        "action": (
            "Create docking event for vessel, enter docking window, survey reason, "
            "expected off-hire, sponsor, target budget, currency, time zone, and yard arrangements."
        ),
        "output": "Project brief",
    },
    {
        "step": "02",
        "lead": "Ship and shore",
        "roles": ["master_ship_staff", "project_engineer"],
        "phase": "Scope & Spec",
        "action": (
            "Nominate defects, maintenance jobs, survey items, standard services, and owner "
            "projects; merge duplicates and record accepted, deferred, or rejected items."
        ),
        "output": "Reconciled register",
    },
    {
        "step": "03",
        "lead": "Technical team",
        "roles": ["project_engineer"],
        "phase": "Scope & Spec",
        "action": (
            "Author numbered jobs, price lines, supply splits, inspection points, and drawings; "
            "review sample with ship and issue numbered specification revision."
        ),
        "output": "Issued specification revision",
    },
    {
        "step": "04",
        "lead": "Procurement",
        "roles": ["procurement"],
        "phase": "Yard & Contracting",
        "action": (
            "Invite yards against revision, log clarifications/addendums, compare like-for-like bids "
            "(keeping original currency and flagging unpriced staging), and record award basis."
        ),
        "output": "Bid comparison & award recommendation",
    },
    {
        "step": "05",
        "lead": "Budget holder",
        "roles": ["budget_holder"],
        "phase": "Yard & Contracting",
        "action": (
            "Approve award, contract value, allowances, and baseline dates; separate owner "
            "commitments and release POs/attendance against job references."
        ),
        "output": "Approved baseline & released POs",
    },
    {
        "step": "06",
        "lead": "Ship and yard",
        "roles": ["master_ship_staff", "shipyard_contractor"],
        "phase": "Pre-Dock Spares",
        "action": (
            "Verify pre-arrival documents, materials, permits/isolations, service attendance, "
            "and readiness snapshots; record arrival and dock entry separately."
        ),
        "output": "Readiness snapshot & dock entry log",
    },
    {
        "step": "07",
        "lead": "Superintendent",
        "roles": ["superintendent", "administrator_auditor"],
        "phase": "Repair Sprint",
        "action": (
            "Agree daily progress, quantities, blockers (preserving underlying % progress), "
            "and variation orders (additions, omissions, cancellations, zero-cost time changes)."
        ),
        "output": "Daily progress report & variation log",
    },
    {
        "step": "08",
        "lead": "Ship and witnesses",
        "roles": ["master_ship_staff", "surveyor_witness"],
        "phase": "Undocking & Closeout",
        "action": (
            "Record inspections, failed tests/rework/retests, signed acceptance, punch items, "
            "and separate undocking, trials, and redelivery records."
        ),
        "output": "Signed test records & redelivery punch list",
    },
    {
        "step": "09",
        "lead": "Finance and technical",
        "roles": ["finance", "project_engineer"],
        "phase": "Undocking & Closeout",
        "action": (
            "Reconcile invoices, credits, and retention; compile completion pack, PMS handoff "
            "(accepted items only vs. partial/deferred review), warranty cases, and lessons learned."
        ),
        "output": "Final account, PMS handoff & warranty archive",
    },
]

WORK_LIBRARY = [
    {"code": "LIB-HULL-01", "discipline": "Hull / Coatings", "template": "Blast & coat tank/hull area per spec rev; record DFT & staging"},
    {"code": "LIB-STEEL-02", "discipline": "Steel", "template": "Crop & renew steel plates/internals; capture measured kg & witness"},
    {"code": "LIB-MECH-03", "discipline": "Machinery", "template": "Overhaul valve/pump/assembly with owner vs. yard supply split"},
    {"code": "LIB-SURV-04", "discipline": "Survey / Tanker", "template": "Class/statutory survey item, TM report, permit & cargo line test"},
    {"code": "LIB-ELEC-05", "discipline": "Electrical / Automation", "template": "Megger/functional test, alarm/venting verification & isolation sign-off"},
]

DEFAULT_DEMO = {
    "workspace": {
        "org_name": "Valad Maritime Demo",
        "owner_scope": "Oceanic Tankers Fleet",
        "currency": "USD",
        "timezone": "UTC+05:30",
        "job_prefix": "J-",
        "approval_limit_usd": 25000.0,
        "licence_status": "Active Commercial Demo",
        "support_access": "Scoped (Approved, 14d expiry)",
    },
    "vessels": [
        {
            "id": "V-DEMO-01",
            "name": "MT Pacific Horizon",
            "imo": "IMO 9482710",
            "vessel_type": "Oil Tanker",
            "owner": "Oceanic Tankers",
            "yard": "Colombo Dockyard",
            "location": "Colombo, LK",
        }
    ],
    "events": [
        {
            "id": "DD-DEMO-101",
            "code": "DD-2027-PH01",
            "vessel": "MT Pacific Horizon",
            "title": "5-Year Special Survey & Tanker Drydock",
            "phase": "Repair Sprint",
            "survey_scope": "ESP Special Survey + Cargo/Ballast",
            "day_0": "2027-02-10",
            "target_undock": "2027-02-28",
            "redelivery": "2027-03-04",
            "actual_arrival": "2027-02-09",
            "actual_dock_entry": "2027-02-10",
            "actual_undock": "Pending",
            "actual_redelivery": "Pending",
            "budget_usd": 100000.0,
            "owner_extra_usd": 12000.0,
            "invoiced_usd": 60000.0,
            "retention_pct": 5.0,
        }
    ],
    "nominations": [
        {
            "id": "NOM-01",
            "source_ref": "CREW-DEF-19",
            "space_tank": "Pump Room / BV-14",
            "description": "Ballast valve BV-14 leaking & seal kit needed",
            "urgency": "High",
            "proposer": "Chief Engineer",
            "review_action": "Merged & Included",
            "defer_note": "",
        }
    ],
    "jobs": [
        {
            "job_no": "J-042",
            "rev": "Rev 1",
            "scope_state": "Issued",
            "award_state": "Awarded",
            "exec_state": "In Progress",
            "board_col": "In Progress",
            "category": "Machinery",
            "space_tank": "Pump Room (BV-14)",
            "title": "Ballast valve BV-14 overhaul & pressure test",
            "supply_split": "Yard overhaul + Owner seal kit",
            "drawing": "DWG-PR-014 Rev 2",
            "permit_status": "Valid Permit + Isolation",
            "progress": 60,
            "blocker": "Awaiting owner seal kit arrival",
            "test_status": "Failed Attempt 1 -> Retest Scheduled",
            "punch_item": "Carryover punch: Final hydro witness sign-off",
            "pms_handoff": "Hold (60% / Partial)",
            "warranty_end": "2028-03-04",
        }
    ],
    "bids": [
        {"yard": "Yard Alpha", "rev": "Rev 1", "currency": "USD", "rate": 40.0, "qty": 100.0, "staging": 0.0, "total": 4000.0, "status": "Complete"},
        {"yard": "Yard Beta", "rev": "Rev 1", "currency": "USD", "rate": 35.0, "qty": 100.0, "staging": 800.0, "total": 4300.0, "status": "Complete"},
    ],
    "variations": [
        {"ref": "VO-001", "job_no": "J-042", "kind": "Addition", "state": "Approved", "delta_usd": 8000.0, "reason": "Steel renewal & tank top pitting"},
        {"ref": "VO-002", "job_no": "J-042", "kind": "Omission", "state": "Approved", "delta_usd": -3000.0, "reason": "Removed redundant valve swap"},
        {"ref": "VO-003", "job_no": "J-042", "kind": "Addition", "state": "Raised", "delta_usd": 2000.0, "reason": "Extra tank coating touch-up pending review"},
    ],
    "materials": [
        {"item": "BV-14 Seal Kit", "job_no": "J-042", "supply": "Owner Supply", "qty_req": "1 set", "eta": "2027-02-14", "status": "Partial / Shortage"}
    ],
    "tanks_and_repairs": [
        {
            "id": "TNK-2P",
            "tank_or_item": "No. 2 Port Wing Tank & Cargo Line",
            "class_or_permit": "Class ESP + Hot/Gas Permit (Valid)",
            "est_qty": "250 kg / 120 m2",
            "meas_qty": "265 kg / 120 m2",
            "accepted_qty": "265 kg (Signed)",
            "disposition": "Awaiting Class TM Sign-off",
        }
    ],
    "daily_reports": [
        {
            "date": "2027-02-12",
            "rev": "Rev 0 (Frozen)",
            "yesterday": "Tank top cleaning & staging setup",
            "next_shift": "Valve overhaul & hydro test prep",
            "blockers": "BV-14 owner seal kit ETA 2027-02-14",
            "forecast_redelivery": "2027-03-04",
        }
    ],
    "audit": [
        {"time": "2026-12-02 10:00 UTC", "actor": "Superintendent", "action": "Demo sandbox initialized with J-042, bids, tanks & daily report"}
    ],
}


def empty_prod_state() -> dict:
    return {
        "workspace": {
            "org_name": "Primary Customer Workspace",
            "owner_scope": "Unassigned Fleet",
            "currency": "USD",
            "timezone": "UTC",
            "job_prefix": "J-",
            "approval_limit_usd": 10000.0,
            "licence_status": "Zero-Data Production Baseline",
            "support_access": "None (Restricted)",
        },
        "vessels": [],
        "events": [],
        "nominations": [],
        "jobs": [],
        "bids": [],
        "variations": [],
        "materials": [],
        "tanks_and_repairs": [],
        "daily_reports": [],
        "audit": [
            {
                "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "actor": "System",
                "action": "Production workspace started at zero records",
            }
        ],
    }


PROD_STATE = empty_prod_state()
DEMO_STATE = json.loads(json.dumps(DEFAULT_DEMO))


def get_store(mode: str) -> dict:
    return DEMO_STATE if mode == "demo" else PROD_STATE


def compute_commercials(store: dict) -> dict:
    award_base = sum(float(e.get("budget_usd") or 0.0) for e in store["events"])
    owner_extra = sum(float(e.get("owner_extra_usd") or 0.0) for e in store["events"])
    invoiced = sum(float(e.get("invoiced_usd") or 0.0) for e in store["events"])
    retention_pct = float(store["events"][0].get("retention_pct") or 5.0) if store["events"] else 5.0

    approved_delta = sum(
        float(v.get("delta_usd") or 0.0)
        for v in store["variations"]
        if v.get("state") in ("Approved", "Instructed", "Reconciled")
    )
    pending_delta = sum(
        float(v.get("delta_usd") or 0.0)
        for v in store["variations"]
        if v.get("state") in ("Raised", "Priced", "Reviewed", "Pending")
    )

    revised_commitment = award_base + approved_delta
    uninvoiced = revised_commitment - invoiced
    expected_yard_cost = revised_commitment + pending_delta
    total_docking_cost = expected_yard_cost + owner_extra
    retention_hold = invoiced * (retention_pct / 100.0)

    return {
        "award_base": award_base,
        "approved_delta": approved_delta,
        "pending_delta": pending_delta,
        "revised_commitment": revised_commitment,
        "invoiced": invoiced,
        "uninvoiced": uninvoiced,
        "expected_yard_cost": expected_yard_cost,
        "owner_extra": owner_extra,
        "total_docking_cost": total_docking_cost,
        "retention_hold": retention_hold,
    }


@app.route("/")
def index():
    role = request.args.get("role", "superintendent")
    if role not in ROLES:
        role = "superintendent"

    mode = request.args.get("mode", "prod")
    if mode not in ("prod", "demo"):
        mode = "prod"

    theme = request.args.get("theme", "light")
    if theme not in ("dark", "light"):
        theme = "light"

    store = get_store(mode)
    role_steps = [r for r in RESPONSIBILITIES if role in r["roles"]]
    comm = compute_commercials(store)

    return render_template(
        "index.html",
        role=role,
        role_label=ROLES[role],
        roles=ROLES,
        phases=PHASES,
        board_columns=BOARD_COLUMNS,
        scope_states=SCOPE_STATES,
        award_states=AWARD_STATES,
        exec_states=EXEC_STATES,
        vo_states=VO_STATES,
        work_library=WORK_LIBRARY,
        mode=mode,
        theme=theme,
        workspace=store["workspace"],
        vessels=store["vessels"],
        events=store["events"],
        nominations=store["nominations"],
        jobs=store["jobs"],
        bids=store["bids"],
        variations=store["variations"],
        materials=store["materials"],
        tanks_and_repairs=store["tanks_and_repairs"],
        daily_reports=store["daily_reports"],
        audit=store["audit"],
        responsibilities=role_steps,
        comm=comm,
    )


@app.route("/api/records", methods=["POST"])
def add_record():
    data = request.get_json(force=True) or {}
    mode = "demo" if data.get("mode") == "demo" else "prod"
    role = data.get("role", "superintendent")
    actor = ROLES.get(role, role)
    kind = data.get("type")
    store = get_store(mode)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if kind == "workspace":
        store["workspace"].update(
            {
                "org_name": (data.get("org_name") or "").strip() or store["workspace"]["org_name"],
                "owner_scope": (data.get("owner_scope") or "").strip() or store["workspace"]["owner_scope"],
                "currency": (data.get("currency") or "USD").strip(),
                "timezone": (data.get("timezone") or "UTC").strip(),
                "job_prefix": (data.get("job_prefix") or "J-").strip(),
                "approval_limit_usd": float(data.get("approval_limit_usd") or 10000.0),
                "support_access": (data.get("support_access") or "None (Restricted)").strip(),
            }
        )
        store["audit"].insert(0, {"time": now, "actor": actor, "action": "Updated workspace & authority rules"})
        return jsonify({"ok": True})

    if kind == "vessel":
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"error": "Vessel name required"}), 400
        v = {
            "id": f"V-{len(store['vessels']) + 1:03d}",
            "name": name,
            "imo": (data.get("imo") or "").strip() or "N/A",
            "vessel_type": (data.get("vessel_type") or "Cargo / Tanker").strip(),
            "owner": (data.get("owner") or "").strip() or store["workspace"]["owner_scope"],
            "yard": (data.get("yard") or "").strip() or "TBD",
            "location": (data.get("location") or "").strip() or "TBD",
        }
        store["vessels"].append(v)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Added vessel {v['name']} ({v['id']})"})
        return jsonify({"ok": True})

    if kind == "event":
        vessel = (data.get("vessel") or "").strip()
        title = (data.get("title") or "").strip()
        if not vessel or not title:
            return jsonify({"error": "Vessel and title required"}), 400
        ev = {
            "id": f"DD-{len(store['events']) + 101}",
            "code": (data.get("code") or "").strip() or f"CODE-{len(store['events']) + 1}",
            "vessel": vessel,
            "title": title,
            "phase": (data.get("phase") or "Scope & Spec").strip(),
            "survey_scope": (data.get("survey_scope") or "Special / Class").strip(),
            "day_0": (data.get("day_0") or "TBD").strip(),
            "target_undock": (data.get("target_undock") or "TBD").strip(),
            "redelivery": (data.get("redelivery") or "TBD").strip(),
            "actual_arrival": (data.get("actual_arrival") or "Pending").strip(),
            "actual_dock_entry": (data.get("actual_dock_entry") or "Pending").strip(),
            "actual_undock": (data.get("actual_undock") or "Pending").strip(),
            "actual_redelivery": (data.get("actual_redelivery") or "Pending").strip(),
            "budget_usd": float(data.get("budget_usd") or 0.0),
            "owner_extra_usd": float(data.get("owner_extra_usd") or 0.0),
            "invoiced_usd": float(data.get("invoiced_usd") or 0.0),
            "retention_pct": float(data.get("retention_pct") or 5.0),
        }
        store["events"].append(ev)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Created docking event {ev['id']} [{ev['phase']}]"})
        return jsonify({"ok": True})

    if kind == "nomination":
        desc = (data.get("description") or "").strip()
        if not desc:
            return jsonify({"error": "Nomination description required"}), 400
        nom = {
            "id": f"NOM-{len(store['nominations']) + 1:02d}",
            "source_ref": (data.get("source_ref") or "SRC-01").strip(),
            "space_tank": (data.get("space_tank") or "General").strip(),
            "description": desc,
            "urgency": (data.get("urgency") or "Normal").strip(),
            "proposer": (data.get("proposer") or actor).strip(),
            "review_action": (data.get("review_action") or "Included").strip(),
            "defer_note": (data.get("defer_note") or "").strip(),
        }
        store["nominations"].append(nom)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Logged nomination {nom['id']} ({nom['review_action']})"})
        return jsonify({"ok": True})

    if kind == "job":
        job_no = (data.get("job_no") or "").strip()
        title = (data.get("title") or "").strip()
        if not job_no or not title:
            return jsonify({"error": "Job no and title required"}), 400
        prog = max(0, min(100, int(float(data.get("progress") or 0))))
        blocker = (data.get("blocker") or "").strip()
        col = "Blocked" if blocker else (data.get("board_col") or "In Progress").strip()
        exec_st = (data.get("exec_state") or "In Progress").strip()
        if col == "Completed" and prog == 100 and not blocker and exec_st != "Accepted":
            exec_st = "Reported Complete"
        job = {
            "job_no": job_no,
            "rev": (data.get("rev") or "Rev 1").strip(),
            "scope_state": (data.get("scope_state") or "Draft").strip(),
            "award_state": (data.get("award_state") or "Proposed").strip(),
            "exec_state": exec_st,
            "board_col": col,
            "category": (data.get("category") or "Machinery").strip(),
            "space_tank": (data.get("space_tank") or "General").strip(),
            "title": title,
            "supply_split": (data.get("supply_split") or "Yard Supply").strip(),
            "drawing": (data.get("drawing") or "N/A").strip(),
            "permit_status": (data.get("permit_status") or "Pending Permit").strip(),
            "progress": prog,
            "blocker": blocker or "None",
            "test_status": (data.get("test_status") or "Pending").strip(),
            "punch_item": (data.get("punch_item") or "None").strip(),
            "pms_handoff": (
                "Accepted for PMS"
                if (exec_st == "Accepted" and prog == 100 and not blocker)
                else "Hold / Review"
            ),
            "warranty_end": (data.get("warranty_end") or "12M Post-Redelivery").strip(),
        }
        store["jobs"].append(job)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Saved job {job['job_no']} ({job['rev']}) [{job['scope_state']} / {job['exec_state']}]"})
        return jsonify({"ok": True})

    if kind == "bid":
        yard = (data.get("yard") or "").strip()
        if not yard:
            return jsonify({"error": "Yard name required"}), 400
        rate = float(data.get("rate") or 0.0)
        qty = float(data.get("qty") or 100.0)
        raw_staging = data.get("staging")
        incomplete = raw_staging is None or str(raw_staging).strip() == ""
        staging = 0.0 if incomplete else float(raw_staging)
        bid = {
            "yard": yard,
            "rev": (data.get("rev") or "Rev 1").strip(),
            "currency": (data.get("currency") or store["workspace"]["currency"]).strip(),
            "rate": rate,
            "qty": qty,
            "staging": staging,
            "total": (rate * qty) + staging,
            "status": "Incomplete (Staging Unpriced)" if incomplete else "Complete",
        }
        store["bids"].append(bid)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Recorded bid from {yard} ({bid['status']})"})
        return jsonify({"ok": True})

    if kind == "variation":
        ref = (data.get("ref") or "").strip()
        if not ref:
            return jsonify({"error": "VO reference required"}), 400
        vo = {
            "ref": ref,
            "job_no": (data.get("job_no") or "General").strip(),
            "kind": (data.get("kind") or "Addition").strip(),
            "state": (data.get("state") or "Raised").strip(),
            "delta_usd": float(data.get("delta_usd") or 0.0),
            "reason": (data.get("reason") or "Scope variation").strip(),
        }
        store["variations"].append(vo)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Logged variation {vo['ref']} [{vo['state']}]"})
        return jsonify({"ok": True})

    if kind == "material":
        item = (data.get("item") or "").strip()
        if not item:
            return jsonify({"error": "Material item required"}), 400
        mat = {
            "item": item,
            "job_no": (data.get("job_no") or "General").strip(),
            "supply": (data.get("supply") or "Owner Supply").strip(),
            "qty_req": (data.get("qty_req") or "1").strip(),
            "eta": (data.get("eta") or "TBD").strip(),
            "status": (data.get("status") or "Open").strip(),
        }
        store["materials"].append(mat)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Logged material {mat['item']} [{mat['status']}]"})
        return jsonify({"ok": True})

    if kind == "tank_repair":
        tank_or_item = (data.get("tank_or_item") or "").strip()
        if not tank_or_item:
            return jsonify({"error": "Tank or repair item required"}), 400
        tr = {
            "id": f"TR-{len(store['tanks_and_repairs']) + 1:02d}",
            "tank_or_item": tank_or_item,
            "class_or_permit": (data.get("class_or_permit") or "Permit / Survey Pending").strip(),
            "est_qty": (data.get("est_qty") or "0").strip(),
            "meas_qty": (data.get("meas_qty") or "0").strip(),
            "accepted_qty": (data.get("accepted_qty") or "Pending Sign-off").strip(),
            "disposition": (data.get("disposition") or "Under Review").strip(),
        }
        store["tanks_and_repairs"].append(tr)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Logged tank/repair {tr['id']} ({tr['disposition']})"})
        return jsonify({"ok": True})

    if kind == "daily_report":
        yesterday = (data.get("yesterday") or "").strip()
        if not yesterday:
            return jsonify({"error": "Yesterday work summary required"}), 400
        dr = {
            "date": (data.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip(),
            "rev": (data.get("rev") or "Rev 0 (Frozen)").strip(),
            "yesterday": yesterday,
            "next_shift": (data.get("next_shift") or "Continue scheduled work").strip(),
            "blockers": (data.get("blockers") or "None").strip(),
            "forecast_redelivery": (data.get("forecast_redelivery") or "On Baseline").strip(),
        }
        store["daily_reports"].append(dr)
        store["audit"].insert(0, {"time": now, "actor": actor, "action": f"Issued frozen daily report for {dr['date']} ({dr['rev']})"})
        return jsonify({"ok": True})

    return jsonify({"error": "Unsupported record type"}), 400


@app.route("/api/export")
def export_state():
    mode = "demo" if request.args.get("mode") == "demo" else "prod"
    store = get_store(mode)
    payload = {
        "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "mode": mode,
        "commercials": compute_commercials(store),
        "data": store,
    }
    return jsonify(payload)


@app.route("/api/reset-demo", methods=["POST"])
def reset_demo():
    global DEMO_STATE
    DEMO_STATE = json.loads(json.dumps(DEFAULT_DEMO))
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)