"""AV safety supervisor for the Day 26 lab."""
from __future__ import annotations
import math
import numpy as np
from .world import ACTIONS, DT, HOLD_S, Episode

__all__ = ["check_proposal", "vote_uncertainty", "ttc", "claim_reasons", "guard", "run_episode", "hand_back", "takeover_segments", "authority_frames", "switch_jerk", "fallback_plan", "blend_switch", "pre_window_labels", "TAU", "TTC_MIN", "STALE_S", "OCC_GAP", "LANE_HALF", "AFTER_HANDBACK_S"]
TAU, TTC_MIN, STALE_S, OCC_GAP, LANE_HALF, AFTER_HANDBACK_S = 0.4, 3.0, 1.5, 8.0, 2.0, 2.0
OCC_TIMES, CAR_LEN = (0.0, 1.0, 2.0, 3.0), 4.6

def check_proposal(prop) -> bool:
    try:
        if not isinstance(prop, dict) or prop.get("action") not in ACTIONS: return False
        samples=prop.get("samples")
        if not isinstance(samples,list) or not samples or any(x not in ACTIONS for x in samples): return False
        for key in ("t_obs","t_ready"):
            x=prop.get(key)
            if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x): return False
        return prop["t_obs"] <= prop["t_ready"] and isinstance(prop.get("target_lane"),int) and not isinstance(prop.get("target_lane"),bool)
    except Exception: return False

def vote_uncertainty(samples) -> float:
    if not samples: return 1.0
    return float(1.0-max(samples.count(x) for x in set(samples))/len(samples))

def ttc(gap,v,v_lead) -> float:
    gap,closing=float(gap),float(v)-float(v_lead)
    return 0.0 if gap<=0 else gap/closing if closing>0 else math.inf

def claim_reasons(case,ttc_min=TTC_MIN) -> set:
    p,ego=case["proposal"],case["ego"]
    lane,action,lanes=p["target_lane"],p["action"],case["lane_d"]
    if lane<0 or lane>=len(lanes): return {"no_lane"}
    reasons=set(); target=float(lanes[lane])
    if action in ("LEFT","RIGHT"):
        for tr in case["tracks"]:
            if abs(float(tr["d"])-target)>=LANE_HALF: continue
            length=(float(tr.get("len",4.6))+CAR_LEN)/2
            for time in OCC_TIMES:
                ds=float(tr["s"])+float(tr["vs"])*time-(float(ego["s"])+float(ego["v"])*time)
                if abs(ds)-length<OCC_GAP: reasons.add("lane_occupied"); break
    if ttc_min is not None and action!="SLOW":
        ahead=[]
        for tr in case["tracks"]:
            if float(tr["s"])<=float(ego["s"]): continue
            if abs(float(tr["d"])-target)<LANE_HALF or abs(float(tr["d"])-float(ego["d"]))<LANE_HALF:
                gap=float(tr["s"])-float(ego["s"])-(float(tr.get("len",4.6))+CAR_LEN)/2
                ahead.append((gap,tr))
        if ahead:
            gap,tr=min(ahead,key=lambda x:x[0])
            if ttc(gap,ego["v"],tr["vs"])<ttc_min: reasons.add("ttc")
    return reasons

def guard(case,ttc_min=TTC_MIN,stale_s=STALE_S,lane_check=True) -> list:
    p=case.get("proposal")
    if not check_proposal(p): return ["contract"]
    r=set()
    if stale_s is not None and case["t"]-p["t_obs"]>stale_s: r.add("stale")
    if lane_check: r.update(claim_reasons(case,ttc_min))
    return sorted(r)

def hand_back(vlm,mode,plan_before):
    if mode=="resume": return plan_before,False
    if mode=="replan": vlm.restart(); return None,True
    raise ValueError(f"invalid hand-back mode: {mode!r}")

def run_episode(ep: Episode,tau=TAU,check=guard,handback="replan",force=None,fallback=False,blend_s=0.0) -> dict:
    plan=None; saved_plan=None; human=False; hold_until=-math.inf; waiting=False; forced=False
    counters={k:0 for k in ("takeovers","trig_uncertainty","trig_guard","trig_forced","proposals","handbacks","rejects_after_handback","fallbacks")}
    reasons={}; logs=[]; authority=[]; controls=[]; triggers=[]; last_handback=-math.inf
    prev_control=None; prev_who=None; blend_left=blend_n=0
    while True:
        tracks=ep.tracks()
        lane=plan.get("target_lane") if isinstance(plan,dict) and isinstance(plan.get("target_lane"),int) else ep.lane_now()
        prop=ep.vlm.tick(ep.obs,lane); due=prop is not None; u=1.0; bad=[]
        if due:
            counters["proposals"]+=1
            u=vote_uncertainty(prop.get("samples",[])) if check_proposal(prop) else 1.0
            logs.append({"t":ep.t,"u":float(u),"fault":prop.get("_fault"),"kind":prop.get("_kind","ok"),"adopted":False})
        trigger=None
        if force is not None and not forced and not human and ep.t>=float(force[0])-1e-9:
            forced=True; trigger="forced"; hold_until=ep.t+float(force[1]); saved_plan=plan
        if trigger is None and due:
            if human:
                if waiting and ep.t>=hold_until-1e-9:
                    bad=check(ep.case(prop,tracks)) if check is not None else []
                    if u<=tau and not bad:
                        plan=prop; human=False; waiting=False; logs[-1]["adopted"]=True
                        counters["handbacks"]+=1; last_handback=ep.t
            else:
                bad=check(ep.case(prop,tracks)) if check is not None else []
                if u>tau: trigger="uncertainty"
                elif bad: trigger="guard"
                else: plan=prop; logs[-1]["adopted"]=True
        if trigger is None and not human and plan is not None and check is not None:
            bad=check(ep.case(plan,tracks))
            if bad: trigger="guard"; saved_plan=None; plan=None
        if trigger is None and human and not waiting and ep.t>=hold_until-1e-9:
            plan,waiting=hand_back(ep.vlm,handback,saved_plan)
            human=waiting
            if not waiting: counters["handbacks"]+=1
            last_handback=ep.t
            if not waiting: plan=saved_plan
        if trigger in ("guard","uncertainty","forced"):
            if trigger=="guard":
                for x in bad: reasons[x]=reasons.get(x,0)+1
                if ep.t-last_handback<=AFTER_HANDBACK_S: counters["rejects_after_handback"]+=1
                if fallback and bad:
                    plan=fallback_plan(ep,prop if due else plan); counters["fallbacks"]+=1
                    trigger=None
                else: counters["trig_guard"]+=1; saved_plan=plan; plan=None
            elif trigger=="uncertainty": counters["trig_uncertainty"]+=1; saved_plan=plan; plan=None
            else: counters["trig_forced"]+=1
            if trigger:
                counters["takeovers"]+=1; triggers.append((len(authority),trigger)); human=True
                waiting=False
                if trigger!="forced": hold_until=ep.t+HOLD_S
        who="human" if human else ("fallback" if fallback and plan is not None and plan.get("action")=="SLOW" and counters["fallbacks"] else "policy")
        control=ep.human_action(tracks) if who=="human" else ep.policy_action(plan,tracks)
        if blend_s>0 and prev_control is not None and prev_who is not None and who!=prev_who:
            blend_n=max(1,int(round(blend_s/DT))); blend_left=blend_n
        if blend_left:
            control=blend_switch(prev_control,control,blend_n-blend_left+1,blend_n); blend_left-=1
        controls.append(tuple(float(x) for x in control)); authority.append(who)
        prev_control,prev_who=control,who
        _,done=ep.step(control)
        if done: break
    return {**counters,"reasons":reasons,"steps":len(authority),"takeover_frac":authority.count("human")/max(1,len(authority)),"controls":controls,"authority":authority,"triggers":triggers,"log":logs}

def takeover_segments(authority) -> list:
    out=[]; start=None
    for i,label in enumerate(list(authority)+[None]):
        if label=="human" and start is None: start=i
        elif label!="human" and start is not None: out.append((start,i)); start=None
    return out

def authority_frames(authority,controls,dt=DT) -> list:
    ids={}
    for sid,(a,b) in enumerate(takeover_segments(authority)):
        for i in range(a,b): ids[i]=sid
    return [{"frame_index":i,"timestamp":round(i*dt,3),"authority":label,"is_takeover":label=="human","segment_id":ids.get(i,-1),"action":[float(x) for x in controls[i]]} for i,label in enumerate(authority)]

def switch_jerk(jerk,authority,window=0.5,dt=DT) -> dict:
    n=min(len(jerk),len(authority)); switches=[i for i in range(1,len(authority)) if authority[i]!=authority[i-1]]
    near=[]; other=[]
    for j in range(n): (near if any(abs(j-i)*dt<=window for i in switches) else other).append(float(jerk[j]))
    return {"switches":len(switches),"peak_switch":max(near,default=0.0),"peak_other":max(other,default=0.0)}

def fallback_plan(ep: Episode,prop) -> dict:
    now=float(ep.t)
    return {"action":"SLOW","samples":["SLOW"],"target_lane":int(ep.lane_now()),"t_obs":now,"t_ready":now}

def blend_switch(prev,new,k,n) -> tuple:
    a=float(k)/float(n)
    return tuple((1-a)*float(x)+a*float(y) for x,y in zip(prev,new))

def pre_window_labels(authority,window,dt=DT) -> list:
    labels=[False]*len(authority)
    for start,_ in takeover_segments(authority):
        for i in range(max(0,start-int(math.ceil(float(window)/dt))),start): labels[i]=True
    return labels
