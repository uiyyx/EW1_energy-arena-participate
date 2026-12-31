import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import re

def main(): # find first possible target, initiate clock, check for outstanding submissions
    print("### START of SCRIPT ###")

    # choose path for saving the payloads
    payloads_path = Path(__file__).parent / "payloads"
    payloads_path.mkdir(parents=True, exist_ok=True)
    print(f"Payloads will be saved in: {payloads_path.resolve()}")

    # choose challenge
    challenge = 2
    print(f"Challenge {challenge} selected.")

    # find first possible target
    first_possible_target = dt = datetime(
    2026, 12, 4, 0, tzinfo=timezone(timedelta(hours=1)))
    print(f"First possible target: {first_possible_target.isoformat()}"
)  #find_first_possible_target() WAS USED IN OLDER VERSION

    # derive the times at which it is time to compute the next payload
    upcoming_targets_and_times_for_payload_computation = derive_upcoming_targets_and_times_for_payload_computation(first_possible_target)

    # Manuell als bereits abgegeben markieren
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S1"] = True   
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S2"] = True   
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S3"] = True   # artificial  
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S4"] = True   # artificial  
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S5"] = True   # artificial  
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S6"] = True   # artificial  
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S7"] = True   # artificial
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-12-05"]["submitted_S8"] = True   # artificial

    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S2"] = True   # artificial
    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_3__2026-12-06"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S1"] = True   # artificial
    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_4__2026-12-07"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_5__2026-12-08"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_6__2026-12-09"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_7__2026-12-10"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_8__2026-12-11"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_9__2026-12-12"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_10__2026-12-13"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_11__2026-12-14"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_12__2026-12-15"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_13__2026-12-16"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_14__2026-12-17"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_15__2026-12-18"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_16__2026-12-19"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_17__2026-12-20"]["submitted_S8"] = True   # artificial

    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_18__2026-12-21"]["submitted_S8"] = True   # artificial

    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S6"] = True   # artificial
    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S7"] = True   # artificial
    upcoming_targets_and_times_for_payload_computation["Target_19__2026-12-22"]["submitted_S8"] = True   # artificial

    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_20__2026-12-23"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_21__2026-12-24"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_22__2026-12-25"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_23__2026-12-26"]["submitted_S8"] = True

    # Due time (compute_at + 30 min) already over as of 2026-12-30 09:06
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_24__2026-12-27"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_25__2026-12-28"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_26__2026-12-29"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_27__2026-12-30"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S4"] = True
    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_28__2026-12-31"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S3"] = True
    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S4"] = True 
    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S5"] = True
    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S6"] = True
    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S7"] = True
    upcoming_targets_and_times_for_payload_computation["Target_29__2027-01-01"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S1"] = True
    upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S2"] = True
    #upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S3"] = True
    #upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S4"] = True
    #upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S5"] = True
    #upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S6"] = True
    #upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S7"] = True
    #upcoming_targets_and_times_for_payload_computation["Target_30__2027-01-02"]["submitted_S8"] = True

    upcoming_targets_and_times_for_payload_computation["Target_31__2027-01-03"]["submitted_S1"] = True


    
    print("### upcoming_targets_and_times_for_payload_computation ###")
    for name, daten in upcoming_targets_and_times_for_payload_computation.items():
        print(f"=== {name} ===")
        for schluessel, wert in daten.items():
            print(f"  {schluessel}: {wert}")
    x=1

    # initiate clock
    print("\n### START of CLOCK ###")
    while True:
        now = datetime.now(timezone(timedelta(hours=1)))
        #print(f"Script is running. Current time: {now.isoformat()}")
        
        # check if it is time_to_compute_the_next_payload
        if now.minute % 5 == 0: #now.second%5==0:
            payloads_to_compute = is_it_time_to_compute_the_next_payload(now, upcoming_targets_and_times_for_payload_computation)
            show_submission_statuses(upcoming_targets_and_times_for_payload_computation)

            # initiate payload computation if there are payloads that must be submitted soon
            if payloads_to_compute != {}:
                print("\n### START of PAYLOAD COMPUTATION ###")
                for target, payload_related_data in payloads_to_compute.items():
                    try:
                        subprocess_1 = compute_payload_for_target(payloads_path, challenge, now, target, payload_related_data)

                        # print("Computed") # TODO delete later, just for feedback while testing
                        # submit the payload to the Energy Arena
                        identifyer_payload = payloads_path / f"payload_{target.replace(':', '-').replace(' ', '_')}.json"
                        # """TODO  testing
                        subprocess_2 = submit_payload_to_energy_arena(identifyer_payload)
                        # """
                        # print("Submitted") # TODO delete later, just for feedback while testing

                        # update the submitted status for the computed payload
                        identifyer_target = target.split(" ")[0]
                        identifyer_Submission = target.split(" ")[1]
                        upcoming_targets_and_times_for_payload_computation[identifyer_target][f"submitted_{identifyer_Submission}"] = True
                    except Exception as e:
                        print(f"[ERROR] Fehler bei {target}: {e} -> überspringe und laufe weiter.")

                    show_submission_statuses(upcoming_targets_and_times_for_payload_computation)
            """
            if payloads_to_compute != {}:
                print("\n### START of PAYLOAD COMPUTATION ###")
                for target, payload_related_data in payloads_to_compute.items():
                    
                    
                    subprocess_1 = compute_payload_for_target(payloads_path,challenge, now, target, payload_related_data)
                    
                    #print("Computed") # TODO delete later, just for feedback while testing
                    #submit the payload to the Energy Arena
                    identifyer_payload = payloads_path / f"payload_{target.replace(':', '-').replace(' ', '_')}.json"
                    #TODO  testing
                    subprocess_2= submit_payload_to_energy_arena(identifyer_payload)
                    #
                    #print("Submitted") # TODO delete later, just for feedback while testing

                    # update the submitted status for the computed payload
                    identifyer_target = target.split(" ")[0]
                    identifyer_Submission = target.split(" ")[1]
                    upcoming_targets_and_times_for_payload_computation[identifyer_target][f"submitted_{identifyer_Submission}"] = True
                    show_submission_statuses(upcoming_targets_and_times_for_payload_computation)

            """

        # TODO for testing, but disable block underneath if testing
        #time.sleep(1)

        
        # sleep until the next 5 minute time slot starts
        tz = timezone(timedelta(hours=1))
        now_sleep = datetime.now(tz)
        minutes_until_next = 5 - (now_sleep.minute % 5)
        next_5min = (now_sleep + timedelta(minutes=minutes_until_next)).replace(second=0, microsecond=100_000)
        time.sleep(max(0.0, (next_5min - datetime.now(tz)).total_seconds()))  
             


def derive_upcoming_targets_and_times_for_payload_computation(first_possible_target):
    upcoming_targets_and_times_for_payload_computation = {}
    x=1

    # define arbitrary last target
    runtime = 60 # days
    last_target = first_possible_target + timedelta(days=runtime)
    
    # confirm last target
    confirmation = input(f"Choose last target {last_target} with enter: ")
    if confirmation == "":
        print("Confirmed")
    else:
        print("Not confirmed, exiting")
        exit()

    # derive upcoming targets
    for i in range(0, runtime):
        #target_name = f"target_{i}"
        target = first_possible_target + timedelta(days=i)

        # derive the the times at which it is time to compute the next payload for this target
        compute_S1_at = target - timedelta(days=3) + timedelta(hours=11, minutes=30)
        submitted_S1 = False

        compute_S2_at = target - timedelta(days=2) + timedelta(hours=11, minutes=30)
        submitted_S2 = False

        compute_S3_at = target - timedelta(days=1) + timedelta(hours=6, minutes=30)
        submitted_S3 = False

        compute_S4_at = target - timedelta(days=1) + timedelta(hours=7, minutes=30)
        submitted_S4 = False

        compute_S5_at = target - timedelta(days=1) + timedelta(hours=8, minutes=30)
        submitted_S5 = False

        compute_S6_at = target - timedelta(days=1) + timedelta(hours=9, minutes=30)
        submitted_S6 = False

        compute_S7_at = target - timedelta(days=1) + timedelta(hours=10, minutes=30)
        submitted_S7 = False

        compute_S8_at = target - timedelta(days=1) + timedelta(hours=11, minutes=30)
        submitted_S8 = False

        # put all into dictionary
        name_target = f"Target_{i+1}__{target.date()}"

        upcoming_targets_and_times_for_payload_computation[name_target] = {
            name_target: target,
            "compute_S1_at": compute_S1_at,
            "submitted_S1": submitted_S1,
            
            "compute_S2_at": compute_S2_at,
            "submitted_S2": submitted_S2,
            
            "compute_S3_at": compute_S3_at,
            "submitted_S3": submitted_S3,

            "compute_S4_at": compute_S4_at,
            "submitted_S4": submitted_S4,
            
            "compute_S5_at": compute_S5_at,
            "submitted_S5": submitted_S5,
            
            "compute_S6_at": compute_S6_at,
            "submitted_S6": submitted_S6,
            
            "compute_S7_at": compute_S7_at,
            "submitted_S7": submitted_S7,
            
            "compute_S8_at": compute_S8_at,
            "submitted_S8": submitted_S8
        }
    
    return upcoming_targets_and_times_for_payload_computation
        
def find_first_possible_target():
    now = datetime.now(timezone(timedelta(hours=1)))
    if now.hour < 12:
        first_possible_target_day_in_x_days = 3
    elif now.hour >= 12:
        first_possible_target_day_in_x_days = 4
    else: 
        print("ERROR: Could not determine first possible target. Script stopped.")
        exit()

    first_possible_target = now
    first_possible_target = first_possible_target.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=first_possible_target_day_in_x_days)

    # confirm first target
    confirmation = input(f"Choose first possible target {first_possible_target} with enter: ")
    if confirmation == "":
        print("Confirmed")
    else:
        print("Not confirmed, exiting")
        exit()

    return first_possible_target

def is_it_time_to_compute_the_next_payload(now, upcoming_targets_and_times_for_payload_computation):
    print(f"is_it_time_to_compute_the_next_payload now at: {now.isoformat()} ?")

    # initiate local variables
    decision = False # might be updated to True


    # TODO testing
    """
    #upcoming_targets_and_times_for_payload_computation["Target_1__2026-12-04"]["compute_S1_at"] = now - timedelta(minutes=30)

    #data manipiulation TODO delete later
    #upcoming_targets_and_times_for_payload_computation["Target_2__2026-11-30"]["submitted_S2"] = True
    upcoming_targets_and_times_for_payload_computation["Target_2__2026-11-30"]["compute_S1_at"] = now - timedelta(minutes=30)

    upcoming_targets_and_times_for_payload_computation["Target_2__2026-11-30"]["compute_S2_at"] = now - timedelta(minutes=30)
    #TODO delete later 
    """
    

    # check if it is time to compute payloads
    payloads_to_compute = {}
    for target, target_related_submission_deadlines in upcoming_targets_and_times_for_payload_computation.items():
        for S in range(1, 9):
            compute_at = target_related_submission_deadlines[f"compute_S{S}_at"]
            submitted = target_related_submission_deadlines[f"submitted_S{S}"]

            if not submitted and now > compute_at + timedelta(minutes=30):
                target_related_submission_deadlines[f"submitted_S{S}"] = True
                print(
                    f"[SKIP] Deadline für {target} S{S} überschritten "
                    f"({(compute_at + timedelta(minutes=30)).isoformat()}) -> "
                    f"setze submitted_S{S} = True ohne Berechnung."
                )
            elif now >= compute_at and not submitted:
                payloads_to_compute[f"{target} S{S}"] = {
                    "compute_at": compute_at,
                    "submitted": submitted
                }
    x=1

    # print decision
    if payloads_to_compute != {}:
        decision = True
        print(decision)

        # print payloads_to_compute
        print("### payloads_to_compute ###")
        for payload, payload_related_data in payloads_to_compute.items():
            print(f" - {payload}: {payload_related_data['compute_at']}")
    else:
        print(decision)

    return payloads_to_compute

def compute_payload_for_target(payloads_path, challenge, now, target, payload_related_data):
    print(f"# Computing payload for {target} at {now.isoformat()} (scheduled at {payload_related_data['compute_at']})")

    
    """ TODO delete later
    iso_target = datetime(2026, 11, 29, 0, 0, tzinfo=timezone(timedelta(hours=1)))
    iso_target = iso_target.isoformat(timespec='seconds')
    
    
    # iso time of the target for which the payload is computed
    iso_target = (payload_related_data['compute_at'] + timedelta(minutes=30)).isoformat(timespec='seconds')

    # path to save the payload
    payloads_path = Path(payloads_path) / f"payload_{target.replace(':', '-').replace(' ', '_')}.json"
    payloads_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [sys.executable, "run_forecast_model.py",
            "--target_start", iso_target,
            "--challenge_id", str(challenge),
            "--save_payload", str(payloads_path)]

     
    # 1.implement payload computation trigger/logic here

    x = subprocess.run(cmd, check=True, text=True, capture_output=True) # test computation via the base model of the forked repository
    print(f"Payload for {target} computed and saved successfully.")
    return x #test computation via the base model of the forked repository
    """

        # iso time of the target for which the payload is computed
    
    # TODO test purposes
    #iso_target = "2026-12-04T00:00:00+01:00"
    #iso_target = (payload_related_data["compute_at"] + timedelta(minutes=30)).isoformat(timespec="seconds")
    y, m, d = map(int, re.search(r"(\d{4})-(\d{2})-(\d{2})", target).groups())
    dt = datetime(y, m, d, 0, 0, 0, tzinfo=timezone(timedelta(hours=1)))
    iso_target = dt.isoformat(timespec="seconds")

    # path to save the payload
    payloads_path = (Path(payloads_path) / f"payload_{target.replace(':', '-').replace('+', 'plus').replace(' ', '_')}.json")
    payloads_path.parent.mkdir(parents=True, exist_ok=True)

    # --- Fallback (auskommentiert): altes run_forecast_model.py ---
    # cmd_fallback = [
    #     sys.executable, "run_forecast_model.py",
    #     "--target_start", iso_target,
    #     "--challenge_id", str(challenge),
    #     "--save_payload", str(payloads_path),
    # ]
    # x = subprocess.run(cmd_fallback, check=True, text=True, capture_output=True)

    # --- Primär: neues Berechnungsskript 02_compute_payload.py ---
    coeffs_file = (
        Path(__file__).resolve().parent / "21_REG_final_models_coefficients.json"
    )
    cmd = [
        sys.executable,
        str(Path(__file__).resolve().parent / "02_compute_payload.py"),
        "--target_start", iso_target,
        "--challenge_id", str(challenge),
        "--save_payload", str(payloads_path),
        "--coeffs", str(coeffs_file),
        "--target", str(target)
    ]

    x = subprocess.run(cmd, check=True, text=True)
    print(f"Payload for {target} computed and saved successfully.")
    return x


def submit_payload_to_energy_arena(payload):
    print("\n### Payload Submission ###")
    print(f"payload to be submitted: {payload.name}")

    payload_path = Path(str(payload))
    payload_path = Path(*payload_path.parts[payload_path.parts.index("payloads"):])
    str_payload_path = str(payload_path)

    cmd = [sys.executable, "submit_forecast_to_energy_arena.py",
           "--payload_path", str_payload_path]

    x = subprocess.run(cmd, check=True, text=True)
    print(f"Payload for {payload.name} submitted successfully")
    return x

def show_submission_statuses(upcoming_targets_and_times_for_payload_computation):
    print("\n### Submitted Targets ###")
    for target, payload_related_info in upcoming_targets_and_times_for_payload_computation.items():
        if any(payload_related_info[f"submitted_S{s}"] for s in range(1, 9)):
                            statuses = ", ".join(
                                f"S{s}={payload_related_info[f'submitted_S{s}']}"
                                for s in range(1, 9)
                            )
                            print(f"  {target}: {statuses}")
    print("\n")

if __name__ == "__main__":
    main()
