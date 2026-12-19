"""Reusable creator navigation, how-it-works mind map, and profile views for DocGuard."""
from __future__ import annotations

import html
import os

import streamlit as st

PRIMARY_NAME = "Anurag Yadav"
PRIMARY_ROLE = "Creator & Full-Stack / AI Developer"
PRIMARY_GITHUB = "https://github.com/Anuragsiy-1"
PRIMARY_LINKEDIN = "https://www.linkedin.com/in/anurag-yadav-87755a275/"
PRIMARY_INSTAGRAM = "https://www.instagram.com/anuragsiy/"
PRIMARY_PORTFOLIO = "https://anuragsiy-1.github.io/files"
PRIMARY_EMAIL = "iamanuragsiy@gmail.com"

CO_CREATOR_NAME = "Ankit Kumar"
CO_CREATOR_ROLE = "Co-Creator & ML / Data Science Developer"
CO_CREATOR_LINKEDIN = "https://www.linkedin.com/in/codewithankit45"
CO_CREATOR_GITHUB = "https://github.com/codewithankit45"
CO_CREATOR_EMAIL = "ankitkumar2777327@gmail.com"

UNIVERSITY_NAME = "Dr. A.P.J. Abdul Kalam Technical University (AKTU)"
COLLEGE_NAME = "IIMT College of Engineering, Greater Noida"


def creator_css() -> str:
    """CSS aligned to DocGuard's navy, teal, and mono visual system."""
    return """
    <style>
    .top-nav{display:flex;justify-content:space-between;align-items:center;gap:1rem;margin:0 0 1.25rem;padding:.55rem .85rem .55rem .75rem;border-radius:16px;background:rgba(255,255,255,.88);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border:1px solid rgba(13,127,136,.16);box-shadow:0 8px 24px rgba(7,29,54,.055)}
    .brand-group{display:flex;align-items:center;gap:.75rem;min-width:0}
    .product-brand{display:inline-flex;align-items:center;gap:.55rem;font-weight:800;color:#092c4a !important;letter-spacing:-.35px;font-size:1.06rem;text-decoration:none !important;white-space:nowrap}
    .product-brand:hover{opacity:.9}
    .dg-mark{display:inline-grid;place-items:center;background:linear-gradient(135deg,#071d36 0%,#0d7f88 100%);color:#fff;width:30px;height:30px;border-radius:9px;font-size:.76rem;font-weight:700;font-family:'DM Mono',monospace;box-shadow:0 4px 10px rgba(13,127,136,.28);flex-shrink:0}
    .brand-divider{width:1px;height:18px;background:#d2e2e8;flex-shrink:0}
    .product-meta{font-family:'DM Mono',monospace;font-size:.66rem;text-transform:uppercase;letter-spacing:.08em;color:#0c6e78;background:#eef8f8;border:1px solid #d1e9ea;padding:.2rem .55rem;border-radius:999px;font-weight:500;white-space:nowrap}
    .nav-actions{display:flex;align-items:center;gap:.55rem;flex-wrap:nowrap;flex-shrink:0}
    .nav-btn-forensics{display:inline-flex;align-items:center;gap:.45rem;padding:.5rem 1.05rem;border-radius:999px;background:linear-gradient(110deg,#071d36 0%,#0b6674 100%);color:#ffffff !important;text-decoration:none !important;font-weight:700;font-size:.82rem;letter-spacing:-.1px;box-shadow:0 6px 16px rgba(7,29,54,.18);white-space:nowrap;transition:transform .18s ease,box-shadow .18s ease}
    .nav-btn-forensics:hover,.nav-btn-forensics:focus-visible{transform:translateY(-1px);box-shadow:0 10px 22px rgba(11,102,116,.28);color:#9bf3ea !important;outline:none}
    .nav-link-subtle{display:inline-flex;align-items:center;padding:.46rem .85rem;border-radius:999px;border:1px solid #d5e5ea;background:transparent;color:#0b4b63 !important;text-decoration:none !important;font-weight:700;font-size:.8rem;white-space:nowrap;transition:all .18s ease}
    .nav-link-subtle:hover,.nav-link-subtle:focus-visible{background:#eef8f8;border-color:#68c1be;color:#073647 !important;outline:none}
    .nav-circle-btn{display:inline-grid;place-items:center;width:36px;height:36px;border-radius:50%;background:transparent;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border:1.5px solid rgba(13,127,136,.42);color:#0a6b74 !important;text-decoration:none !important;font-family:'DM Mono',monospace;font-weight:700;font-size:.88rem;flex-shrink:0;transition:all .2s ease}
    .nav-circle-btn:hover,.nav-circle-btn:focus-visible{background:rgba(13,127,136,.1);border-color:#0d7f88;transform:scale(1.07);box-shadow:0 0 0 4px rgba(13,127,136,.12);outline:none}

    .how-circle-wrap{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;margin:2.4rem 0 1.4rem;gap:.6rem}
    .how-circle-btn{display:inline-grid;place-items:center;width:72px;height:72px;border-radius:50%;background:transparent;backdrop-filter:blur(12px);border:1.5px solid rgba(11,137,145,.48);color:#095d68 !important;text-decoration:none;font-size:1.45rem;font-weight:700;box-shadow:0 8px 24px rgba(9,44,74,.08),inset 0 0 0 1px rgba(255,255,255,.55);transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease,background .22s ease}
    .how-circle-btn:hover,.how-circle-btn:focus-visible{transform:translateY(-3px) scale(1.05);background:rgba(13,127,136,.08);border-color:#0d7f88;box-shadow:0 14px 30px rgba(13,127,136,.18),0 0 0 6px rgba(13,127,136,.09);outline:none}
    .how-circle-label{font-weight:800;color:#092c4a;font-size:.94rem;letter-spacing:-.2px}
    .how-circle-sub{font-family:'DM Mono',monospace;font-size:.71rem;color:#0a7e87;letter-spacing:.05em;text-transform:uppercase}

    .creator-strip{margin:2.4rem -2.6rem -3rem;padding:1.05rem 2.65rem;background:#071d36;color:#d6ebf2;display:flex;justify-content:space-between;align-items:center;gap:1rem;font-size:.83rem}
    .creator-strip a{display:inline-flex;align-items:center;gap:.45rem;color:#fff;text-decoration:none;font-weight:700}
    .creator-strip a:hover,.creator-strip a:focus-visible{color:#8ee7df;text-decoration:underline;text-underline-offset:4px;outline:none}
    .creator-arrow{transition:transform .18s ease}
    .creator-strip a:hover .creator-arrow,.creator-strip a:focus-visible .creator-arrow{transform:translateX(4px)}

    .creator-back{display:inline-flex;align-items:center;gap:.45rem;color:#0b6878;text-decoration:none;font-family:'DM Mono',monospace;font-size:.76rem;text-transform:uppercase;letter-spacing:.06em;margin-bottom:1rem;font-weight:600}
    .creator-back:hover,.creator-back:focus-visible{text-decoration:underline;text-underline-offset:4px}

    /* Mind map & How-it-works vibrant palette */
    .how-hero{padding:2.5rem 2.7rem;border-radius:24px;background:radial-gradient(circle at 90% 15%,rgba(225,29,72,.42) 0,rgba(225,29,72,0) 38%),radial-gradient(circle at 12% 85%,rgba(99,102,241,.38) 0,rgba(99,102,241,0) 40%),radial-gradient(circle at 65% 95%,rgba(14,165,164,.30) 0,rgba(14,165,164,0) 36%),linear-gradient(130deg,#091933 0%,#162447 52%,#2a183b 100%);color:#fff;margin-bottom:1.35rem;box-shadow:0 20px 44px rgba(15,23,42,.24);border:1px solid rgba(255,255,255,.10)}
    .how-hero .eyebrow{color:#fda4af}
    .how-hero h1{margin:0;color:#fff;font-size:2.6rem;letter-spacing:-1.5px;font-weight:800}
    .how-hero p{max-width:680px;margin:.6rem 0 0;color:#e2e8f0;font-size:1rem;line-height:1.65}
    .how-pills{display:flex;flex-wrap:wrap;gap:.55rem;margin-top:1.25rem}
    .how-pill{padding:.34rem .72rem;border-radius:999px;font-size:.74rem;font-weight:700;letter-spacing:.02em;border:1px solid transparent}
    .how-pill.p-teal{background:rgba(20,184,166,.18);border-color:rgba(94,234,212,.45);color:#99f6e4}
    .how-pill.p-indigo{background:rgba(99,102,241,.22);border-color:rgba(165,180,252,.45);color:#c7d2fe}
    .how-pill.p-amber{background:rgba(245,158,11,.20);border-color:rgba(252,211,77,.45);color:#fde68a}
    .how-pill.p-red{background:rgba(225,29,72,.22);border-color:rgba(253,164,175,.48);color:#fecdd3}

    .mindmap-shell{padding:1.75rem;border-radius:24px;background:radial-gradient(circle at 10% 10%,rgba(14,165,164,.09),transparent 42%),radial-gradient(circle at 90% 12%,rgba(225,29,72,.09),transparent 42%),radial-gradient(circle at 50% 95%,rgba(99,102,241,.09),transparent 46%),linear-gradient(160deg,#ffffff,#f8fafc);border:1px solid #e2e8f0;box-shadow:0 14px 36px rgba(15,23,42,.06);margin:1rem 0 1.7rem}
    .mindmap-hub{max-width:390px;margin:0 auto 1.35rem;padding:1.15rem 1.45rem;border-radius:20px;background:linear-gradient(125deg,#0f172a 0%,#312e81 52%,#9f1239 100%);color:#fff;text-align:center;box-shadow:0 14px 30px rgba(49,46,129,.28);position:relative;border:1px solid rgba(255,255,255,.16)}
    .mindmap-hub .hub-kicker{font-family:'DM Mono',monospace;font-size:.68rem;letter-spacing:.1em;text-transform:uppercase;color:#fda4af}
    .mindmap-hub h2{margin:.2rem 0 .25rem;font-size:1.3rem;color:#fff;letter-spacing:-.4px}
    .mindmap-hub p{margin:0;font-size:.82rem;color:#e2e8f0}
    .mindmap-stem{width:3px;height:24px;border-radius:99px;background:linear-gradient(180deg,#be123c,#6366f1,#0d9488);margin:0 auto}
    .mindmap-rail{height:3px;border-radius:99px;background:linear-gradient(90deg,#0d9488 0%,#6366f1 35%,#d97706 68%,#e11d48 100%);margin:0 8% 1.15rem;opacity:.85}
    .mindmap-branches{display:grid;grid-template-columns:repeat(4,1fr);gap:.9rem}
    .mm-node{padding:1.12rem;border-radius:18px;background:#fff;border:1px solid #e2e8f0;box-shadow:0 8px 20px rgba(15,23,42,.05);position:relative;transition:transform .2s ease,box-shadow .2s ease}
    .mm-node:hover{transform:translateY(-3px);box-shadow:0 14px 28px rgba(15,23,42,.09)}
    .mm-node:before{content:'';position:absolute;top:-1.18rem;left:50%;width:2px;height:1.18rem;background:#94a3b8}
    .mm-tag{display:inline-block;font-family:'DM Mono',monospace;font-size:.66rem;letter-spacing:.07em;text-transform:uppercase;font-weight:700;padding:.2rem .5rem;border-radius:999px;margin-bottom:.35rem}
    .mm-node h3{margin:.22rem 0 .5rem;font-size:1rem;color:#0f172a}
    .mm-list{list-style:none;padding:0;margin:0;display:grid;gap:.38rem}
    .mm-list li{font-size:.79rem;color:#475569;padding-left:.85rem;position:relative;line-height:1.42}
    .mm-list li:before{content:'•';position:absolute;left:0;font-weight:900}

    .mm-seal{background:linear-gradient(160deg,#ffffff,#ecfeff);border-top:4px solid #0d9488;border-color:#99f6e4;border-top-color:#0d9488}
    .mm-seal:before{background:#0d9488}
    .mm-seal .mm-tag{background:#ccfbf1;color:#0f766e}
    .mm-seal .mm-list li:before{color:#0d9488}

    .mm-registry{background:linear-gradient(160deg,#ffffff,#eef2ff);border-top:4px solid #4f46e5;border-color:#c7d2fe;border-top-color:#4f46e5}
    .mm-registry:before{background:#4f46e5}
    .mm-registry .mm-tag{background:#e0e7ff;color:#3730a3}
    .mm-registry .mm-list li:before{color:#4f46e5}

    .mm-verify{background:linear-gradient(160deg,#ffffff,#fffbeb);border-top:4px solid #d97706;border-color:#fde68a;border-top-color:#d97706}
    .mm-verify:before{background:#d97706}
    .mm-verify .mm-tag{background:#fef3c7;color:#92400e}
    .mm-verify .mm-list li:before{color:#d97706}

    .mm-forensics{background:linear-gradient(160deg,#ffffff,#fff1f2);border-top:4px solid #e11d48;border-color:#fecdd3;border-top-color:#e11d48}
    .mm-forensics:before{background:#e11d48}
    .mm-forensics .mm-tag{background:#ffe4e6;color:#9f1239}
    .mm-forensics .mm-list li:before{color:#e11d48}

    .workflow-map{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:1.1rem;margin:1.2rem 0 1.6rem}
    .workflow-step{position:relative;padding:1.35rem;border:1px solid #e2e8f0;border-radius:18px;min-height:185px;box-shadow:0 8px 22px rgba(15,23,42,.05);transition:transform .2s ease,box-shadow .2s ease}
    .workflow-step:hover{transform:translateY(-2px);box-shadow:0 14px 28px rgba(15,23,42,.08)}
    .workflow-step:after{content:'→';position:absolute;right:-.86rem;top:43%;z-index:2;width:1.65rem;height:1.65rem;display:grid;place-items:center;border-radius:50%;color:#fff;font-weight:800;box-shadow:0 6px 14px rgba(15,23,42,.18)}
    .workflow-step:last-child:after{display:none}
    .workflow-num{font-family:'DM Mono',monospace;font-size:.72rem;letter-spacing:.08em;font-weight:700}
    .workflow-step h2{font-size:1.1rem;color:#0f172a;margin:.45rem 0}
    .workflow-step p{color:#475569;font-size:.84rem;line-height:1.58;margin:0}

    .ws-1{background:linear-gradient(145deg,#ffffff,#f0fdfa);border-color:#99f6e4;border-left:5px solid #0d9488}
    .ws-1 .workflow-num{color:#0f766e}
    .ws-1:after{background:linear-gradient(135deg,#0d9488,#4f46e5)}

    .ws-2{background:linear-gradient(145deg,#ffffff,#eef2ff);border-color:#c7d2fe;border-left:5px solid #4f46e5}
    .ws-2 .workflow-num{color:#3730a3}
    .ws-2:after{background:linear-gradient(135deg,#4f46e5,#e11d48)}

    .ws-3{background:linear-gradient(145deg,#ffffff,#fff1f2);border-color:#fecdd3;border-left:5px solid #e11d48}
    .ws-3 .workflow-num{color:#9f1239}

    .stack-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.85rem;margin:1rem 0 1.3rem}
    .stack-item{padding:1.05rem 1.1rem;border:1px solid #e2e8f0;border-radius:16px;background:#fff;box-shadow:0 4px 14px rgba(15,23,42,.04);border-left:4px solid #0d9488}
    .stack-item b{display:block;color:#0f172a;font-size:.92rem}
    .stack-item span{display:block;color:#475569;font-size:.79rem;line-height:1.48;margin-top:.35rem}
    .stack-item.st-teal{border-left-color:#0d9488;background:linear-gradient(135deg,#fff,#f0fdfa)}
    .stack-item.st-indigo{border-left-color:#4f46e5;background:linear-gradient(135deg,#fff,#eef2ff)}
    .stack-item.st-red{border-left-color:#e11d48;background:linear-gradient(135deg,#fff,#fff1f2)}
    .stack-item.st-amber{border-left-color:#d97706;background:linear-gradient(135deg,#fff,#fffbeb)}
    .stack-item.st-emerald{border-left-color:#059669;background:linear-gradient(135deg,#fff,#ecfdf5)}
    .stack-item.st-violet{border-left-color:#7c3aed;background:linear-gradient(135deg,#fff,#f5f3ff)}

    .workflow-summary{margin-top:.9rem;padding:1rem 1.2rem;border-radius:14px;background:linear-gradient(105deg,#fff1f2,#eef2ff 52%,#f0fdfa);border:1px solid #e2e8f0;color:#1e293b;line-height:1.6}
    .workflow-links{display:flex;gap:.75rem;flex-wrap:wrap;margin-top:1.15rem}
    .workflow-links a{padding:.5rem .95rem;border-radius:999px;border:1px solid #cbd5e1;background:#fff;color:#0f172a !important;font-weight:700;font-size:.82rem;text-decoration:none !important;transition:all .18s ease}
    .workflow-links a:hover,.workflow-links a:focus-visible{transform:translateY(-1px);border-color:#e11d48;color:#9f1239 !important;background:#fff1f2;outline:none}

    /* Creators dedicated sections — dark obsidian glass + deep crimson transparency */
    .creators-stage{margin:-0.35rem -1.2rem 0;padding:1.25rem 1.4rem 1.7rem;border-radius:24px;background:linear-gradient(145deg,#071426 0%,#0b1d35 55%,#14213d 100%);border:1px solid rgba(255,255,255,.10);box-shadow:0 22px 52px rgba(2,6,23,.32)}
    .creators-hero{padding:2rem 2.25rem;border-radius:20px;background:rgba(255,255,255,.065);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);color:#f8fafc;margin-bottom:1rem;box-shadow:inset 0 1px 0 rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.11);position:relative;overflow:hidden}
    .creators-hero:after{content:'';position:absolute;top:-40%;right:-8%;width:320px;height:320px;border-radius:50%;background:radial-gradient(circle,rgba(225,29,72,.30),transparent 68%);pointer-events:none}
    .creators-hero .eyebrow{color:#fb7185;letter-spacing:.12em}
    .creators-hero h1{margin:0;color:#ffffff;font-size:2.6rem;letter-spacing:-1.4px;font-weight:800;position:relative}
    .creators-hero p{max-width:650px;margin:.6rem 0 0;color:#e5eef7;font-size:1rem;line-height:1.68;position:relative}

    .creator-profile{padding:1.45rem;border-radius:20px;backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);box-shadow:0 14px 34px rgba(0,0,0,.25),inset 0 1px 0 rgba(255,255,255,.10);margin-bottom:1rem;transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease;position:relative;overflow:hidden}
    .creator-profile:hover{transform:translateY(-3px);box-shadow:0 28px 64px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.16)}
    .creator-ay{background:radial-gradient(circle at 95% 8%,rgba(225,29,72,.24),transparent 42%),radial-gradient(circle at 5% 95%,rgba(127,29,29,.22),transparent 40%),rgba(10,10,18,.84);border:1px solid rgba(251,113,133,.30);border-top:1.5px solid rgba(244,63,94,.60)}
    .creator-ak{background:radial-gradient(circle at 95% 8%,rgba(129,140,248,.22),transparent 42%),radial-gradient(circle at 5% 95%,rgba(159,18,57,.22),transparent 40%),rgba(9,11,22,.84);border:1px solid rgba(165,180,252,.30);border-top:1.5px solid rgba(129,140,248,.56)}

    .creator-head{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:1rem;padding-bottom:1.2rem;border-bottom:1px solid rgba(255,255,255,.09)}
    .creator-id{display:flex;align-items:center;gap:1rem}
    .creator-avatar{width:60px;height:60px;border-radius:18px;background:linear-gradient(135deg,rgba(225,29,72,.88),rgba(88,15,40,.92));border:1px solid rgba(253,164,175,.38);color:#fff;display:grid;place-items:center;font-weight:800;font-size:1.2rem;letter-spacing:-.5px;flex-shrink:0;box-shadow:0 12px 26px rgba(225,29,72,.28),inset 0 1px 0 rgba(255,255,255,.25)}
    .creator-ak .creator-avatar{background:linear-gradient(135deg,rgba(99,102,241,.86),rgba(136,19,55,.88));border-color:rgba(199,210,254,.38);box-shadow:0 12px 26px rgba(99,102,241,.28),inset 0 1px 0 rgba(255,255,255,.25)}
    .creator-role{font-family:'DM Mono',monospace;color:#fda4af;text-transform:uppercase;letter-spacing:.09em;font-size:.7rem;font-weight:600}
    .creator-ak .creator-role{color:#c7d2fe}
    .creator-head h2{color:#ffffff;margin:.2rem 0 .22rem;font-size:1.52rem;letter-spacing:-.5px}
    .creator-sub{color:#d7e3ee;font-size:.84rem;margin:0}
    .creator-links{display:flex;flex-wrap:wrap;gap:.5rem}
    .creator-links a{padding:.44rem .82rem;border:1px solid rgba(255,255,255,.25);border-radius:999px;color:#ffffff !important;background:rgba(255,255,255,.12);backdrop-filter:blur(10px);text-decoration:none !important;font-weight:700;font-size:.78rem;transition:all .18s ease}
    .creator-ay .creator-links a:hover{background:rgba(225,29,72,.24);border-color:rgba(251,113,133,.58);color:#fff !important;box-shadow:0 0 16px rgba(225,29,72,.22)}
    .creator-ak .creator-links a:hover{background:rgba(99,102,241,.26);border-color:rgba(165,180,252,.58);color:#fff !important;box-shadow:0 0 16px rgba(99,102,241,.22)}

    .creator-cols{display:grid;grid-template-columns:1.15fr 1fr;gap:1.15rem;margin-top:1.2rem}
    .creator-box{padding:1.1rem 1.2rem;border-radius:18px;background:rgba(255,255,255,.075);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.13);box-shadow:inset 0 1px 0 rgba(255,255,255,.09)}
    .creator-box h3{margin:0 0 .6rem;font-size:.82rem;color:#fb7185;font-family:'DM Mono',monospace;text-transform:uppercase;letter-spacing:.08em}
    .creator-ak .creator-box h3{color:#a5b4fc}
    .creator-box p{margin:0 0 .55rem;color:#ffffff;font-size:.84rem;line-height:1.58}
    .creator-box ul{margin:0;padding-left:1.1rem;color:#dce7f1;font-size:.83rem;line-height:1.58}
    .creator-box li{margin-bottom:.36rem}
    .skill-tags{display:flex;flex-wrap:wrap;gap:.42rem;margin-top:.65rem}
    .skill-tag{padding:.26rem .64rem;border-radius:999px;background:rgba(225,29,72,.22);border:1px solid rgba(251,113,133,.46);color:#fff1f2;font-size:.73rem;font-weight:700;backdrop-filter:blur(8px)}
    .creator-ak .skill-tag{background:rgba(99,102,241,.24);border-color:rgba(165,180,252,.46);color:#f1f5ff}
    .creator-note{padding:1.1rem 1.3rem;border-radius:16px;background:rgba(255,255,255,.08);backdrop-filter:blur(14px);border:1px solid rgba(251,113,133,.28);color:#edf4fa;line-height:1.6;font-size:.88rem;margin:0}
    .creator-summary{margin:1rem 0 .8rem;color:#e6eef6;line-height:1.62;font-size:.88rem;max-width:860px}.creator-focus{display:flex;flex-wrap:wrap;gap:.42rem;margin-top:.75rem}.creator-focus span{padding:.28rem .62rem;border:1px solid rgba(255,255,255,.18);border-radius:999px;background:rgba(255,255,255,.08);color:#f8fafc;font-size:.74rem;font-weight:700}

    @media(max-width:900px){.mindmap-branches{grid-template-columns:repeat(2,1fr)}.mindmap-rail{display:none}.mm-node:before{display:none}.creator-cols{grid-template-columns:1fr}}
    @media(max-width:700px){.creator-strip{margin-left:-1rem;margin-right:-1rem;padding:1rem;align-items:flex-start;flex-direction:column}.workflow-map,.stack-grid,.mindmap-branches{grid-template-columns:1fr}.workflow-step:after{content:'↓';right:auto;left:calc(50% - .75rem);top:auto;bottom:-.82rem}.top-nav{flex-direction:column;align-items:stretch;gap:.65rem;padding:.65rem .75rem}.nav-actions{flex-wrap:wrap;justify-content:flex-start}.brand-divider,.product-meta{display:none}}
    </style>
    """


def _creator_email() -> str | None:
    value = os.getenv("DOCGUARD_CREATOR_EMAIL", PRIMARY_EMAIL).strip()
    return value if "@" in value else None


def _co_creator_name() -> str | None:
    return os.getenv("DOCGUARD_CO_CREATOR_NAME", CO_CREATOR_NAME).strip() or CO_CREATOR_NAME


def render_top_navigation(active: str = "home") -> None:
    """Render the top navigation bar with a prominent button to the AI Forensics section."""
    forensics_btn = (
        "<a class='nav-btn-forensics' href='?view=analyze' target='_self' "
        "aria-label='Open the AI Forensics unverified document analyzer'>AI Forensics →</a>"
        if active != "analyze"
        else "<a class='nav-btn-forensics' href='?view=home' target='_self'>← Seal &amp; Verify</a>"
    )
    st.markdown(
        f"<header class='top-nav'>"
        f"<div class='brand-group'>"
        f"<a class='product-brand' href='?view=home' target='_self'>"
        f"<span class='dg-mark'>DG</span>DocGuard</a>"
        f"<span class='brand-divider' aria-hidden='true'></span>"
        f"<span class='product-meta'>Document Integrity</span></div>"
        f"<nav class='nav-actions' aria-label='Primary navigation'>"
        f"{forensics_btn}"
        f"<a class='nav-link-subtle' href='?view=creators' target='_self'>Creators</a>"
        f"<a class='nav-circle-btn' href='?view=how-it-works' target='_self' title='How DocGuard works' aria-label='How DocGuard works'>?</a>"
        f"</nav></header>",
        unsafe_allow_html=True,
    )


def render_creator_strip() -> None:
    """Render a keyboard-accessible bottom credit strip."""
    co_creator = _co_creator_name()
    credit = f"Created by {PRIMARY_NAME}" + (f" &amp; {html.escape(co_creator)}" if co_creator else "")
    st.markdown(
        f"<footer class='creator-strip' aria-label='Creator information'>"
        f"<span>{credit}</span>"
        f"<a href='?view=creators' target='_self' aria-label='Open the creator dashboard'>"
        f"Meet the creators <span class='creator-arrow' aria-hidden='true'>→</span></a></footer>",
        unsafe_allow_html=True,
    )


def render_how_it_works_strip() -> None:
    """Render a transparent, circular glassmorphic button for the How DocGuard Works page."""
    st.markdown(
        "<div class='how-circle-wrap'>"
        "<a class='how-circle-btn' href='?view=how-it-works' target='_self' "
        "aria-label='Open How DocGuard works mind map and architecture'>?</a>"
        "<span class='how-circle-label'>How DocGuard works</span>"
        "<span class='how-circle-sub'>Interactive Mind Map · Architecture · Trust Flow</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def creator_view_requested() -> bool:
    return st.query_params.get("view") == "creators"


def workflow_view_requested() -> bool:
    return st.query_params.get("view") == "how-it-works"


def analyze_view_requested() -> bool:
    return st.query_params.get("view") == "analyze"


def render_workflow_dashboard() -> None:
    """Show the project mind map, architecture, format matrix, and technology stack."""
    render_top_navigation(active="how-it-works")
    st.markdown(
        "<nav aria-label='How it works navigation'><a class='creator-back' href='?view=home' target='_self'>← Back to Seal &amp; Verify</a></nav>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<main><section class='how-hero'><div class='eyebrow'>System Architecture</div>"
        "<h1>How DocGuard works</h1>"
        "<p>An end-to-end document integrity platform combining ECDSA P-256 cryptographic sealing, "
        "a private SQLite evidence registry, SSIM visual comparison, and explainable CNN tamper detection.</p>"
        "<div class='how-pills'>"
        "<span class='how-pill p-teal'>01 · Cryptographic Sealing</span>"
        "<span class='how-pill p-indigo'>02 · Private SQLite Registry</span>"
        "<span class='how-pill p-amber'>03 · Dual-Layer Verification</span>"
        "<span class='how-pill p-red'>04 · AI Tamper Forensics</span>"
        "</div></section>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div class='module-kicker'>System architecture mind map</div>"
        "<section class='mindmap-shell' aria-label='DocGuard system mind map'>"
        "<div class='mindmap-hub'><div class='hub-kicker'>Core Engine</div>"
        "<h2>DocGuard Platform</h2><p>Cryptographic Trust + Private Registry + Explainable AI</p></div>"
        "<div class='mindmap-stem'></div><div class='mindmap-rail'></div>"
        "<div class='mindmap-branches'>"
        "<article class='mm-node mm-seal'><div class='mm-tag'>Branch 01 · Seal</div><h3>Cryptographic Identity</h3>"
        "<ul class='mm-list'><li>Compute SHA-256 file digest</li><li>Sign manifest with ECDSA P-256</li><li>Embed Doc ID into PDF, DOCX, or Image</li><li>Issue clean, normal-looking file</li></ul></article>"
        "<article class='mm-node mm-registry'><div class='mm-tag'>Branch 02 · Registry</div><h3>Private Evidence Store</h3>"
        "<ul class='mm-list'><li>Store signed manifest in SQLite</li><li>Save rendered visual baseline PNG</li><li>Keep certificates off the document</li><li>Append immutable audit log event</li></ul></article>"
        "<article class='mm-node mm-verify'><div class='mm-tag'>Branch 03 · Verify</div><h3>Dual-Layer Validation</h3>"
        "<ul class='mm-list'><li>Lookup by embedded ID or SHA-256</li><li>Verify ECDSA signature &amp; byte hash</li><li>Compare page via SSIM visual diff</li><li>Export PDF verification certificate</li></ul></article>"
        "<article class='mm-node mm-forensics'><div class='mm-tag'>Branch 04 · Forensics</div><h3>Unverified AI Review</h3>"
        "<ul class='mm-list'><li>Render page for unknown documents</li><li>Run calibrated CNN tamper detector</li><li>Generate probability heatmap overlay</li><li>Optional public text snippet lookup</li></ul></article>"
        "</div></section>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div class='module-kicker'>End-to-end trust flow</div>"
        "<section class='workflow-map' aria-label='DocGuard trust flow'>"
        "<article class='workflow-step ws-1'><div class='workflow-num'>01 / ISSUE</div><h2>Seal the original</h2>"
        "<p>Upload a PDF, Word (.docx), or image. DocGuard fingerprints it with SHA-256, signs the manifest with ECDSA P-256, and embeds a Document ID.</p></article>"
        "<article class='workflow-step ws-2'><div class='workflow-num'>02 / VALIDATE</div><h2>Verify against registry</h2>"
        "<p>Recipients upload the received file—no JSON sidecar needed. The service checks the cryptographic signature, exact hash, and visual baseline.</p></article>"
        "<article class='workflow-step ws-3'><div class='workflow-num'>03 / INVESTIGATE</div><h2>Explain with AI</h2>"
        "<p>For unsealed scans or screenshots, the CNN detector highlights compact suspicious regions on a heatmap so a human reviewer knows where to inspect.</p></article>"
        "</section>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div class='module-kicker'>Technology stack</div>"
        "<section class='stack-grid' aria-label='Technologies used'>"
        "<article class='stack-item st-teal'><b>Frontend &amp; UI</b><span>Streamlit, Custom CSS, Manrope, DM Mono</span></article>"
        "<article class='stack-item st-indigo'><b>Service &amp; Registry</b><span>Python, SQLite, JSON, pytest</span></article>"
        "<article class='stack-item st-red'><b>Cryptographic Trust</b><span>SHA-256, ECDSA P-256, cryptography</span></article>"
        "<article class='stack-item st-amber'><b>Document Parsing</b><span>PyMuPDF (fitz), python-docx, OOXML, qrcode</span></article>"
        "<article class='stack-item st-emerald'><b>Visual Forensics</b><span>Pillow, OpenCV, SSIM, Tesseract OCR</span></article>"
        "<article class='stack-item st-violet'><b>AI &amp; Reporting</b><span>PyTorch, torchvision, ReportLab PDF</span></article>"
        "</section>"
        "<p class='workflow-summary'><b>Design principle:</b> Cryptography proves exact byte-level provenance for issued documents, while AI forensics provides transparent, human-in-the-loop evidence for unverified files.</p>"
        "<div class='workflow-links'><a href='?view=home' target='_self'>Open Seal &amp; Verify →</a>"
        "<a href='?view=analyze' target='_self'>Open AI Forensics →</a>"
        "<a href='?view=creators' target='_self'>Meet the creators →</a></div></main>",
        unsafe_allow_html=True,
    )
    render_creator_strip()


def render_creator_dashboard() -> None:
    """Render a focused, quick-loading project-team page."""
    email = _creator_email()
    co_creator = _co_creator_name()
    email_link = f"<a href='mailto:{html.escape(email)}'>Email</a>" if email else ""
    render_top_navigation(active="creators")
    st.markdown("<nav aria-label='Creator dashboard navigation'><a class='creator-back' href='?view=home' target='_self'>← Back to Seal &amp; Verify</a></nav>", unsafe_allow_html=True)
    st.markdown(
        "<main class='creators-stage'><section class='creators-hero'><div class='eyebrow'>Project Team</div>"
        "<h1>Meet the Creators</h1><p>The team behind DocGuard's cryptographic sealing and explainable AI document-review workflow.</p></section>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<section class='creator-profile creator-ay' aria-label='Anurag Yadav profile'><div class='creator-head'>"
        f"<div class='creator-id'><div class='creator-avatar'>AY</div><div><div class='creator-role'>{PRIMARY_ROLE}</div>"
        f"<h2>{PRIMARY_NAME}</h2><p class='creator-sub'>Full-stack development · Machine learning · Greater Noida, India</p></div></div>"
        f"<div class='creator-links'><a href='{PRIMARY_GITHUB}' target='_blank' rel='noopener noreferrer'>GitHub ↗</a>"
        f"<a href='{PRIMARY_LINKEDIN}' target='_blank' rel='noopener noreferrer'>LinkedIn ↗</a>"
        f"<a href='{PRIMARY_PORTFOLIO}' target='_blank' rel='noopener noreferrer'>Portfolio ↗</a>{email_link}</div></div>"
        "<p class='creator-summary'>Leads DocGuard's application design, cryptographic document workflow, private verification registry, and AI-assisted analysis experience.</p>"
        "<div class='creator-focus'><span>Python</span><span>Java &amp; Spring Boot</span><span>React</span><span>OpenCV &amp; CNN</span><span>Blockchain</span></div></section>",
        unsafe_allow_html=True,
    )
    if co_creator:
        st.markdown(
            f"<section class='creator-profile creator-ak' aria-label='Ankit Kumar profile'><div class='creator-head'>"
            f"<div class='creator-id'><div class='creator-avatar'>AK</div><div><div class='creator-role'>{CO_CREATOR_ROLE}</div>"
            f"<h2>{html.escape(co_creator)}</h2><p class='creator-sub'>Data science · Machine learning · Software development</p></div></div>"
            f"<div class='creator-links'><a href='{CO_CREATOR_GITHUB}' target='_blank' rel='noopener noreferrer'>GitHub ↗</a>"
            f"<a href='{CO_CREATOR_LINKEDIN}' target='_blank' rel='noopener noreferrer'>LinkedIn ↗</a>"
            f"<a href='mailto:{CO_CREATOR_EMAIL}'>Email</a></div></div>"
            "<p class='creator-summary'>Contributes data-analysis and machine-learning work, including evidence interpretation, model evaluation, and AI-forensics research support.</p>"
            "<div class='creator-focus'><span>Python</span><span>TensorFlow</span><span>Scikit-learn</span><span>SQL</span><span>Power BI</span></div></section>",
            unsafe_allow_html=True,
        )
    st.markdown("<p class='creator-note'><b>DocGuard</b> combines cryptographic verification with human-first AI forensics. AI findings guide review; they never replace a final human decision.</p></main>", unsafe_allow_html=True)
    render_creator_strip()


def _render_creator_dashboard_detailed_legacy() -> None:
    """Render dedicated, detailed sections for each creator and their AKTU major project background."""
    email = _creator_email()
    co_creator = _co_creator_name()
    render_top_navigation(active="creators")
    st.markdown(
        "<nav aria-label='Creator dashboard navigation'><a class='creator-back' href='?view=home' target='_self'>← Back to Seal &amp; Verify</a></nav>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<main class='creators-stage'><section class='creators-hero'><div class='eyebrow'>Project Team</div>"
        "<h1>Meet the Creators</h1>"
        "<p>Meet the developers behind DocGuard — combining cryptographic document sealing "
        "with explainable AI tampering detection.</p></section>",
        unsafe_allow_html=True,
    )

    # Section 1: Anurag Yadav
    email_link = f"<a href='mailto:{html.escape(email)}'>Email</a>" if email else ""
    st.markdown(
        f"<section class='creator-profile creator-ay' aria-label='Anurag Yadav profile'>"
        f"<div class='creator-head'>"
        f"<div class='creator-id'><div class='creator-avatar'>AY</div>"
        f"<div><div class='creator-role'>{PRIMARY_ROLE}</div>"
        f"<h2>{PRIMARY_NAME}</h2>"
        f"<p class='creator-sub'>Software Developer · Machine Learning · Full-Stack · Greater Noida, India</p></div></div>"
        f"<div class='creator-links'>"
        f"<a href='{PRIMARY_GITHUB}' target='_blank' rel='noopener noreferrer'>GitHub ↗</a>"
        f"<a href='{PRIMARY_LINKEDIN}' target='_blank' rel='noopener noreferrer'>LinkedIn ↗</a>"
        f"<a href='{PRIMARY_PORTFOLIO}' target='_blank' rel='noopener noreferrer'>Portfolio ↗</a>"
        f"<a href='{PRIMARY_INSTAGRAM}' target='_blank' rel='noopener noreferrer'>Instagram ↗</a>"
        f"{email_link}</div></div>"
        f"<div class='creator-cols'>"
        f"<div class='creator-box'><h3>Experience &amp; Research</h3>"
        f"<p><b>Gen AI Intern — IBM, Lucknow</b> (Jun 2026 – Jul 2026)</p>"
        f"<ul><li>Built an AI-based Fraud Detection web app (Python, Flask, ML) with a login-protected dashboard, real-time predictions, and CSV export.</li>"
        f"<li>Scored 100% in the Generative AI &amp; ML assessment and earned Gold (80%) in Nasscom FutureSkills Prime EDA.</li></ul>"
        f"<p style='margin-top:.7rem'><b>Publication — IJIRT (Impact Factor 8.017, Dec 2025)</b></p>"
        f"<ul><li>Co-authored <i>Human Emotion Recognition Using Recent Technologies</i> (ISSN 2349-6002, Vol. 12, Issue 7).</li></ul></div>"
        f"<div class='creator-box'><h3>Projects, Skills &amp; Certifications</h3>"
        f"<ul><li><b>AI Certificate Verification Platform:</b> Java, Spring Boot, Ethereum smart contracts, Solidity &amp; Web3 for immutable hash verification.</li>"
        f"<li><b>Expense Tracker Application:</b> Full-stack Spring Boot, MySQL REST APIs &amp; React.js frontend.</li></ul>"
        f"<div class='skill-tags'>"
        f"<span class='skill-tag'>Java</span><span class='skill-tag'>Spring Boot</span><span class='skill-tag'>Python</span>"
        f"<span class='skill-tag'>Flask</span><span class='skill-tag'>React.js</span><span class='skill-tag'>MySQL</span>"
        f"<span class='skill-tag'>CNN &amp; OpenCV</span><span class='skill-tag'>DSA</span><span class='skill-tag'>Blockchain</span>"
        f"</div>"
        f"<p style='margin-top:.65rem;font-size:.78rem'><b>Certs:</b> Google Data Analytics · NASSCOM Gen AI · SUNY Buffalo Blockchain Basics · Technoledge IoT</p>"
        f"</div></div></section>",
        unsafe_allow_html=True,
    )

    # Section 2: Ankit Kumar
    if co_creator:
        st.markdown(
            f"<section class='creator-profile creator-ak' aria-label='Ankit Kumar profile'>"
            f"<div class='creator-head'>"
            f"<div class='creator-id'><div class='creator-avatar'>AK</div>"
            f"<div><div class='creator-role'>{CO_CREATOR_ROLE}</div>"
            f"<h2>{html.escape(co_creator)}</h2>"
            f"<p class='creator-sub'>Data Science · Machine Learning · Software Development</p></div></div>"
            f"<div class='creator-links'>"
            f"<a href='{CO_CREATOR_GITHUB}' target='_blank' rel='noopener noreferrer'>GitHub ↗</a>"
            f"<a href='{CO_CREATOR_LINKEDIN}' target='_blank' rel='noopener noreferrer'>LinkedIn ↗</a>"
            f"<a href='mailto:{CO_CREATOR_EMAIL}'>Email</a></div></div>"
            f"<div class='creator-cols'>"
            f"<div class='creator-box'><h3>Internship &amp; Core Focus</h3>"
            f"<p><b>Data Analyst Intern — Elevance Skills</b> (3 Months)</p>"
            f"<ul><li>Built a real-time Google Play Store Data Analytics pipeline analyzing app performance, ratings, and user engagement with Python (Pandas, NumPy).</li>"
            f"<li>Conducted data cleaning, EDA, and trend visualization using Matplotlib, Seaborn, and Plotly.</li></ul>"
            f"<p style='margin-top:.7rem'><b>Core CS Foundation</b></p>"
            f"<ul><li>DBMS, Operating Systems, Computer Networks, OOPs, and Data Structures &amp; Algorithms.</li></ul></div>"
            f"<div class='creator-box'><h3>Projects, Skills &amp; Certifications</h3>"
            f"<ul><li><b>AI-Powered Document Forgery &amp; Tampering Detection:</b> ELA, EXIF metadata, OCR, CNN tampering classifier, heatmaps &amp; PDF reports.</li>"
            f"<li><b>ML &amp; Analytics Suite:</b> Customer Churn Prediction (Streamlit), Human Emotion Recognition, Heart Disease Prediction, Fake News Detection (NLP/TF-IDF) &amp; Power BI Sales Dashboard.</li></ul>"
            f"<div class='skill-tags'>"
            f"<span class='skill-tag'>Python</span><span class='skill-tag'>C++</span><span class='skill-tag'>Java</span>"
            f"<span class='skill-tag'>TensorFlow</span><span class='skill-tag'>Scikit-learn</span><span class='skill-tag'>Pandas &amp; NumPy</span>"
            f"<span class='skill-tag'>SQL &amp; MongoDB</span><span class='skill-tag'>Streamlit</span><span class='skill-tag'>Power BI</span>"
            f"</div>"
            f"<p style='margin-top:.65rem;font-size:.78rem'><b>Certs:</b> Generative AI (Microsoft) · Data Science (IBM) · Data Analytics (Google)</p>"
            f"</div></div></section>",
            unsafe_allow_html=True,
        )

    st.markdown(
        "<p class='creator-note'><b>DocGuard</b> brings together cryptographic document verification "
        "and human-first AI forensics in one transparent workflow.</p></main>",
        unsafe_allow_html=True,
    )
    render_creator_strip()
