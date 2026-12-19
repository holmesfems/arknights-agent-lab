"""Explicit experimental modes. Apply to a local subclass or a fresh benchmark process."""
def configure(cls, mode):
    cls.impact_stats=cls.guide_before_move=cls.search_ticks=cls.contact_ticks=False
    if mode in ("direct-impact","direct-guide","direct-search","direct-contact3","direct-ce6"):
        configure(cls,"direct-local-bounce-transition")
        cls.impact_stats=True
        cls.guide_before_move=mode!="direct-impact"
        cls.search_ticks=mode in ("direct-search","direct-ce6")
        cls.contact_ticks=mode in ("direct-contact3","direct-ce6")
        return cls
    cls.aura_body=False
    base,_,part=mode.rpartition("-")
    if base in ("direct-local-bounce","direct-local-bounce-transition") and part=="aura":
        configure(cls,base)
        cls.aura_body=True
        return cls
    if base in ("direct-local-bounce","direct-nerve-bounce") and part in ("knives","begin","transition"):
        configure(cls,base)
        # Reuse the extracted Ines clips without changing any other attack rule.
        timings=configure(type("Timings",(),{}),"direct-intro")
        if part!="begin":
            cls.ally_clips=timings.ally_clips
        if part!="knives":
            cls.entry_clips=timings.entry_clips
        return cls
    cls.chain_speeds=None
    bounce={"direct-tile-bounce":"direct-tile-primary","direct-local-bounce":"direct-local-primary",
            "direct-nerve-bounce":"direct-nerve-primary"}
    if mode in bounce:
        configure(cls,bounce[mode])
        from pathlib import Path
        import json
        fields=json.loads(Path(__file__).with_name("chain_resource.json").read_text("utf8"))["fields"]
        cls.chain_speeds=(fields["_speed"],fields["_speedAfterFirstReach"])
        return cls
    primary={"direct-tile-primary":"direct-tile", "direct-nerve-primary":"direct-imprint-nerve",
             "direct-local-primary":"direct-local-expose"}
    if mode in primary:
        configure(cls,primary[mode])
        cls.chain_policy="primary"
        return cls
    # Factorial comparison. Keep ground gate and spawn clocks independent
    # of the stamp damage phase and the S3 nerve model.
    if mode=="direct-imprint-radius":
        configure(cls, "direct-imprint-tile")
        cls.profile_nerve_radius=True
        return cls
    if mode in ("direct-tile-nerve", "direct-imprint-nerve"):
        configure(cls, "direct-tile" if mode=="direct-tile-nerve" else "direct-imprint-tile")
        cls.roster_trag=True
        cls.first_nerve_frames=2
        cls.profile_nerve_radius=True
        return cls
    cls.water_hidden=mode in ("direct-water-expose","direct-local-expose")
    if cls.water_hidden:
        mode="direct-local-water" if mode=="direct-local-expose" else "direct-water-entry"
    cls.water_clip=None
    cls.water_guard=mode in ("direct-water-entry","direct-water-change","direct-local-water")
    cls.water_change=mode=="direct-water-change"
    if cls.water_guard or mode=="direct-water-motion":
        import json
        from pathlib import Path
        cls.water_clip=json.loads(Path(__file__).with_name("water_timing.json").read_text("utf8"))
        mode="direct-fish-heal" if mode=="direct-local-water" else "direct-tile-heal"
    # Diagnostic middle of a 7-9 frame movement sensitivity window.
    cls.fish_wait_frames=8 if mode in ("direct-fish-wait","direct-fish-heal","direct-tile-heal") else 0
    cls.prisoner_heal=mode in ("direct-prisoner","direct-fish-heal","direct-tile-heal")
    if cls.fish_wait_frames or cls.prisoner_heal:
        mode="direct-tile" if mode=="direct-tile-heal" else "direct-local"
    cls.local_turn=mode in ("direct-local", "direct-local-cage")
    if cls.local_turn:
        mode=mode.replace("local","inset")
    cls.trimmed_leg=mode in ("direct-trimmed", "direct-trimmed-cage")
    if cls.trimmed_leg:
        mode=mode.replace("trimmed","inset")
    cls.inset_turn=mode in ("direct-inset", "direct-inset-cage")
    cls.catch_soldier=mode in ("direct-soldier-cage", "direct-inset-cage")
    if cls.inset_turn or cls.catch_soldier:
        mode="direct-body-stamp"
    snapshots={"direct-snap-tile":"direct-tile", "direct-snap-body":"direct-body-stamp",
               "direct-snap-once":"direct-tile-once", "direct-snap-area":"direct-soldier-area"}
    cls.snapshot_nerve=mode in snapshots
    mode=snapshots.get(mode,mode)
    cls.chain_policy=None
    for policy in ("lock", "once"):
        if mode in ("direct-chain-"+policy, "direct-tile-"+policy):
            cls.chain_policy=policy
            mode="direct-tile" if mode.startswith("direct-tile-") else "direct-body-stamp"
            break
    cls.block_widths=None
    if mode in ("direct-body-leg","direct-body-stamp"):
        import json
        from pathlib import Path
        cls.block_widths=json.loads(Path(__file__).with_name("body_width.json").read_text("utf8"))["actors"]
        mode=mode.replace("direct-body-","direct-open-")
    cls.open_leg=mode in ("direct-open-leg","direct-open-stamp")
    cls.stamp_frames=8 if mode in ("direct-open-stamp","direct-wave-eight") else None
    if cls.open_leg or cls.stamp_frames:
        mode="direct-soldier-contact"
    cls.soldier_start=None
    soldier_bases={"direct-soldier-contact":"direct-write-line",
                   "direct-soldier-tile":"direct-tile","direct-soldier-area":"direct-nerve-area"}
    cls.absorb_contact=mode in soldier_bases
    if cls.absorb_contact or mode in ("direct-soldier-event","direct-soldier-start"):
        import json
        from pathlib import Path
        timing=json.loads(Path(__file__).with_name("soldier_start.json").read_text("utf8"))
        delay=timing["event" if mode=="direct-soldier-event" else "length"]
        cls.soldier_start=(timing["actor"],delay/timing["hz"])
        mode=soldier_bases.get(mode,"direct-write-line")
    cls.stone_tile_width=mode=="direct-write-line"
    if cls.stone_tile_width:
        mode="direct-write-clip"
    write_mode=mode if mode in ("direct-write-event","direct-write-clip") else None
    if write_mode:
        mode="direct-nerve-area"
    cls.profile_nerve_radius=mode in ("direct-nerve-area","direct-nerve-area3")
    mode={"direct-nerve-area":"direct-nerve2","direct-nerve-area3":"direct-nerve3"}.get(mode,mode)
    cls.first_nerve_frames={"direct-nerve2":2,"direct-nerve3":3}.get(mode)
    cls.roster_trag=cls.first_nerve_frames is not None or mode in ("direct-potential","direct-tile-potential")
    if cls.roster_trag:
        mode="direct-tile" if mode=="direct-tile-potential" else "direct-stone-rank"
    cls.stone_route_priority=mode=="direct-stone-rank"
    resume=mode in ("direct-stone-rank","direct-resume")
    if resume:
        mode="direct-imprint-active"
    cls.active_impact_dp=mode=="direct-imprint-active"
    if cls.active_impact_dp:
        mode="direct-imprint"
    phase={"direct-imprint":"direct-periodic","direct-imprint-tile":"direct-tile"}
    cls.stamp_lead=10/30 if mode in phase else 0
    mode=phase.get(mode,mode)
    cls.wave_clock={"direct-queue":"queue","direct-stamp":"stamp","direct-periodic":"periodic"}.get(mode)
    if cls.wave_clock:
        mode="direct-bend-tile"
    cls.tile_block=mode in ("direct-tile","direct-bend-tile")
    mode={"direct-tile":"direct-mag-disk","direct-bend-tile":"direct-bend-disk"}.get(mode,mode)
    cls.diagonal_exit=mode in ("direct-bend","direct-bend-disk")
    mode={"direct-bend":"direct-mag-entry","direct-bend-disk":"direct-mag-disk"}.get(mode,mode)
    cls.pulse_disk=mode=="direct-mag-disk"
    if cls.pulse_disk:
        mode="direct-mag-entry"
    cls.mag_clip=None
    mag_entry=mode=="direct-mag-entry"
    if mag_entry or mode=="direct-mag-attack":
        import json
        from pathlib import Path
        data=json.loads(Path(__file__).with_name("ally_timing.json").read_text("utf8"))
        clip=data["allies"]["char_248_mgllan"]["Attack"]
        cls.mag_clip=(clip["event"]/data["hz"],clip["length"]/data["hz"])
        mode="direct-wang-entry"
    cls.deploy_mode=None
    cls.deploy_clips=None
    if mode in ("direct-guard","direct-born","direct-arrival","direct-wang-entry"):
        import json
        from pathlib import Path
        cls.deploy_mode=mode.split("-")[1]
        cls.deploy_clips=json.loads(Path(__file__).with_name("deploy_timing.json").read_text("utf8"))["clips"]
        if mode=="direct-wang-entry":
            # Only the ordinary attack gate has video support for this operator.
            cls.deploy_mode="motion"
            supported={"char_2027_wang"}
            if mag_entry:
                supported.add("char_248_mgllan")
            cls.deploy_clips={k:v for k,v in cls.deploy_clips.items() if k in supported}
        mode="direct-rank"
    cls.cached_rank=mode in ("direct-rank","direct-rank-base")
    mode={"direct-rank":"direct-loop-round","direct-rank-base":"direct-resource"}.get(mode,mode)
    cls.closure_entry=None
    if mode in ("direct-loop","direct-loop-pull","direct-loop-round"):
        import json
        from pathlib import Path
        table=json.loads(Path(__file__).with_name("intro_timing.json").read_text("utf8"))
        duration=table["clips"]["char_4228_closur"]["Skill_2_Begin"]/table["hz"]
        cls.closure_entry=(duration,mode=="direct-loop-round")
        cls.project_pull=mode!="direct-loop"
        mode="direct-resource"
    else:
        cls.project_pull=False
    cls.entry_clips=None
    if mode in ("direct-intro","direct-pull-intro"):
        import json
        from pathlib import Path
        clips=json.loads(Path(__file__).with_name("intro_timing.json").read_text("utf8"))
        cls.entry_clips={k:{n:v/clips["hz"] for n,v in row.items()} for k,row in clips["clips"].items()}
        mode="direct-ally" if mode=="direct-intro" else "direct-pull"
    cls.rescale_expiry=mode in ("direct-rescale","direct-pull-rescale","direct-fullcycle")
    mode={"direct-rescale":"direct-ally","direct-pull-rescale":"direct-pull",
          "direct-fullcycle":"direct-pull-dual"}.get(mode,mode)
    cls.speed_on_hit=mode in ("direct-steal","direct-pull-steal")
    mode={"direct-steal":"direct-ally","direct-pull-steal":"direct-pull"}.get(mode,mode)
    cls.project_pull=cls.project_pull or mode in ("direct-pull","direct-pull-dual","direct-pull-base")
    mode={"direct-pull":"direct-ally","direct-pull-dual":"direct-dual",
          "direct-pull-base":"direct-income"}.get(mode,mode)
    cls.flight_heights=None
    if mode=="direct-altitude":
        import json
        from pathlib import Path
        cls.flight_heights=json.loads(Path(__file__).with_name("flight_heights.json").read_text("utf8"))["heights"]
        mode="direct-income"
    cls.ally_clips=None
    if mode in ("direct-ally","direct-dual"):
        import json
        from pathlib import Path
        data=json.loads(Path(__file__).with_name("ally_timing.json").read_text("utf8"))
        cls.ally_clips={key:{anim:(clip["event"]/data["hz"],clip["length"]/data["hz"])
                             for anim,clip in clips.items()} for key,clips in data["allies"].items()}
        mode="direct-resource" if mode=="direct-dual" else "direct-income"
    cls.resource_attacks=None
    cls.finish_motion=mode=="direct-recovery"
    if mode in ("direct-resource","direct-recovery"):
        import json
        from pathlib import Path
        table=json.loads(Path(__file__).with_name("resource_timing.json").read_text("utf8"))
        cls.resource_attacks={key:(clip["event"]/table["hz"],clip["length"]/table["hz"])
                              for key,clip in table["enemies"].items()}
        mode="direct-ceiling"
    cls.limit_slow_animation=mode=="direct-ceiling"
    if cls.limit_slow_animation:
        mode="direct-income"
    cls.keep_secondary=mode=="direct-fill"
    cls.hostile_frames=mode=="direct-frames"
    cls.late_secondary=mode in ("direct-select","direct-combined","direct-fill")
    cls.scaled_hostile=mode in ("direct-swing","direct-combined","direct-fill","direct-frames")
    if cls.late_secondary or cls.scaled_hostile:
        mode="direct-income"
    impact_income=mode in ("direct-income","direct-hit","direct-hit-nearest")
    mode={"direct-hit":"direct-ines","direct-hit-nearest":"direct-nearest"}.get(mode,mode)
    cls.ines_expiry=mode in ("direct-income","direct-expiry")
    if cls.ines_expiry:
        mode="direct-nearest"
    cls.ines_period={"direct-carry":"carry","direct-interval":"ceil","direct-nearest":"nearest"}.get(mode)
    cls.ines_split_motion=bool(cls.ines_period) or mode=="direct-ines"
    if cls.ines_split_motion:
        mode="direct-pulse"
    cls.mag_center_motion=mode=="direct-pulse"
    if cls.mag_center_motion:
        mode="direct-closure"
    cls.closure_normal_phase=None
    if mode=="direct-closure":
        import json
        from pathlib import Path
        data=json.loads(Path(__file__).with_name("closure_phase.json").read_text("utf8"))
        cls.closure_normal_phase=data["frames"]/data["hz"]
        mode="direct-mantra"
    cls.mantra_phase=None
    cls.mantra_start_only=False
    if mode in ("direct-mantra","direct-mantra-start"):
        from pathlib import Path
        import json
        phase=json.loads(Path(__file__).with_name("mantra_phase.json").read_text("utf8"))
        cls.mantra_phase=phase["frames"]/phase["hz"]
        cls.mantra_start_only=mode=="direct-mantra-start"
        mode="direct-contact"
    cls.write_windup=cls.write_recovery=0.
    if write_mode:
        import json
        from pathlib import Path
        timing=json.loads(Path(__file__).with_name("write_clip.json").read_text("utf8"))
        cls.write_windup=timing["event"]/timing["hz"]
        if write_mode=="direct-write-clip":
            cls.write_recovery=(timing["length"]-timing["event"])/timing["hz"]
    if mode in ("direct-ink","direct-ink-edge"):
        import json
        from pathlib import Path
        fx=json.loads(Path(__file__).with_name("ink_marker.json").read_text("utf8"))
        cls.write_windup=fx["markers"]["Glow"]
        mode=mode.replace("direct-ink","direct-rejoin")
    cls.rejoin_motion=resume or mode in ("direct-rejoin","direct-rejoin-edge")
    cls.stable_stone_edge=mode in ("direct-edge","direct-rejoin-edge")
    if cls.stable_stone_edge or cls.rejoin_motion:
        mode="direct-contact"
    if mode not in ("old","new","3d","3d-range","3d-writer","release","direct","direct-writer","direct-retry","direct-entry","direct-circle","direct-capture","direct-orb","direct-tangent","direct-contact"):
        raise ValueError(mode)
    cls.entry_motion=mode in ("direct-entry","direct-circle","direct-capture","direct-orb","direct-tangent","direct-contact")
    cls.capture_motion=mode in ("direct-capture","direct-orb","direct-tangent","direct-contact")
    cls.trag_projectile=mode=="direct-orb"
    cls.tangent_motion=mode in ("direct-tangent","direct-contact")
    cls.actor_radii=None
    if mode=="direct-contact":
        from pathlib import Path
        import json
        cls.actor_radii=json.loads(Path(__file__).with_name("actor_radii.json").read_text("utf8"))
    cls.entry_circle=mode=="direct-circle"
    cls.retry_lost_aim=mode=="direct-retry" or cls.entry_motion
    cls.direct_trag_s3=mode.startswith("direct")
    cls.apk_motion=mode!="old"
    cls.motion_3d=mode.startswith("3d") or (mode=="release" or cls.direct_trag_s3)
    cls.range_3d=mode=="3d-range"
    cls.writer_velocity=10 if mode in ("3d-writer","direct-writer","direct-retry","direct-entry","direct-circle","direct-capture","direct-orb","direct-tangent","direct-contact") else 0
    cls.ines_s2_dp="launch" if (mode=="release" or cls.direct_trag_s3) else "start"
    # Prior from r7/wideb/release_scan, not an APK OnAttack event.
    # The video-based 15F windup in battle.py already scales with current ASPD.
    cls.ines_s2_windup_f=9 if (mode=="release" or cls.direct_trag_s3) and not cls.entry_motion else None
    if impact_income:
        cls.ines_s2_dp="impact"
    return cls
