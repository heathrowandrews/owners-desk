/* Crisp, original XP-style SVG icons for Owner's Desk (MIT licensed, zero proprietary assets). */
(function () {
  const ICONS = {
    bliss: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2868e8"/><stop offset="65%" stop-color="#7ec0ff"/><stop offset="100%" stop-color="#d8eeff"/></linearGradient>
        <linearGradient id="hill1" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#8cd148"/><stop offset="100%" stop-color="#3c8a1e"/></linearGradient>
        <linearGradient id="hill2" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#69b82f"/><stop offset="100%" stop-color="#2b6e14"/></linearGradient>
      </defs>
      <rect x="2" y="3" width="28" height="26" rx="4" fill="url(#sky)" stroke="#1b479e" stroke-width="1.5"/>
      <ellipse cx="11" cy="10" rx="5" ry="2.2" fill="#fff" opacity=".88"/>
      <ellipse cx="22" cy="12" rx="4" ry="1.8" fill="#fff" opacity=".78"/>
      <path d="M2 22 Q11 14 21 20 T30 19 L30 27 Q30 29 28 29 L4 29 Q2 29 2 27 Z" fill="url(#hill1)"/>
      <path d="M2 25 Q16 18 30 24 L30 27 Q30 29 28 29 L4 29 Q2 29 2 27 Z" fill="url(#hill2)"/>
      <rect x="3" y="4" width="26" height="6" rx="3" fill="#fff" opacity=".18"/>
    </svg>`,

    terminal: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="tframe" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#4e94f8"/><stop offset="100%" stop-color="#194cb5"/></linearGradient>
        <linearGradient id="tscr" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#1c2331"/><stop offset="100%" stop-color="#0d1118"/></linearGradient>
      </defs>
      <rect x="2" y="4" width="28" height="24" rx="3.5" fill="url(#tframe)" stroke="#133a8a" stroke-width="1.4"/>
      <rect x="4.5" y="9" width="23" height="16.5" rx="1.5" fill="url(#tscr)"/>
      <circle cx="25.5" cy="6.5" r="1.1" fill="#ff7d6b"/>
      <circle cx="22.3" cy="6.5" r="1.1" fill="#ffd166"/>
      <path d="M8 14 L12 17 L8 20" fill="none" stroke="#5ce07f" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
      <line x1="14" y1="20" x2="20" y2="20" stroke="#7eb6ff" stroke-width="2" stroke-linecap="round"/>
    </svg>`,

    inbox: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="tray" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#7eb9ff"/><stop offset="100%" stop-color="#2c6cd6"/></linearGradient>
        <linearGradient id="arr" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#7be055"/><stop offset="100%" stop-color="#2d8a1d"/></linearGradient>
      </defs>
      <path d="M5 16 L8 10 H24 L27 16 V26 Q27 28 25 28 H7 Q5 28 5 26 Z" fill="url(#tray)" stroke="#194596" stroke-width="1.4"/>
      <path d="M6 17 H12 L13.5 20 H18.5 L20 17 H26 V26 H6 Z" fill="#e8f1ff" opacity=".92"/>
      <path d="M16 4 V14 M11.5 10.5 L16 15 L20.5 10.5" fill="none" stroke="url(#arr)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`,

    notes: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="paper" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fffef5"/><stop offset="100%" stop-color="#f2ead0"/></linearGradient>
        <linearGradient id="head" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#4e8ef5"/><stop offset="100%" stop-color="#255dc4"/></linearGradient>
      </defs>
      <rect x="5" y="3" width="22" height="26" rx="2.5" fill="url(#paper)" stroke="#8c7d58" stroke-width="1.4"/>
      <rect x="5" y="3" width="22" height="5.5" rx="2" fill="url(#head)"/>
      <line x1="9" y1="13" x2="23" y2="13" stroke="#7d90b0" stroke-width="1.5" stroke-linecap="round"/>
      <line x1="9" y1="17.5" x2="21" y2="17.5" stroke="#7d90b0" stroke-width="1.5" stroke-linecap="round"/>
      <line x1="9" y1="22" x2="18" y2="22" stroke="#7d90b0" stroke-width="1.5" stroke-linecap="round"/>
    </svg>`,

    computer: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="mon" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#eef3fa"/><stop offset="100%" stop-color="#b4c0d4"/></linearGradient>
        <linearGradient id="disp" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#3a86f7"/><stop offset="100%" stop-color="#1745a8"/></linearGradient>
      </defs>
      <rect x="3" y="4" width="26" height="19" rx="2.5" fill="url(#mon)" stroke="#5c6b82" stroke-width="1.4"/>
      <rect x="5.5" y="6.5" width="21" height="13.5" rx="1" fill="url(#disp)"/>
      <path d="M5.5 16 Q13 13 26.5 17 V20 H5.5 Z" fill="#63ba38" opacity=".9"/>
      <rect x="13" y="23" width="6" height="3" fill="#909db2"/>
      <rect x="8.5" y="25.5" width="15" height="3" rx="1.2" fill="url(#mon)" stroke="#5c6b82" stroke-width="1.2"/>
    </svg>`,

    control: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f7f5eb"/><stop offset="100%" stop-color="#d8d3be"/></linearGradient>
      </defs>
      <rect x="3" y="4" width="26" height="24" rx="3" fill="url(#panel)" stroke="#7c7868" stroke-width="1.4"/>
      <line x1="8" y1="11" x2="24" y2="11" stroke="#6c82a3" stroke-width="2" stroke-linecap="round"/>
      <circle cx="14" cy="11" r="3" fill="#3278e8" stroke="#18479c" stroke-width="1.2"/>
      <line x1="8" y1="18" x2="24" y2="18" stroke="#6c82a3" stroke-width="2" stroke-linecap="round"/>
      <circle cx="20" cy="18" r="3" fill="#4aad34" stroke="#226616" stroke-width="1.2"/>
      <line x1="8" y1="24" x2="24" y2="24" stroke="#6c82a3" stroke-width="2" stroke-linecap="round"/>
      <circle cx="11" cy="24" r="2.6" fill="#f09224" stroke="#995308" stroke-width="1.2"/>
    </svg>`,

    health: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="sh" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#6fd451"/><stop offset="100%" stop-color="#28821d"/></linearGradient>
      </defs>
      <path d="M16 3 L27 7 V15 C27 22 22 27 16 29 C10 27 5 22 5 15 V7 Z" fill="url(#sh)" stroke="#1b5913" stroke-width="1.5"/>
      <path d="M10.5 16.5 L14.2 20.2 L22 12" fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`,

    piece: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="pz" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#ffb84d"/><stop offset="100%" stop-color="#d97214"/></linearGradient>
      </defs>
      <path d="M6 10 H12 A3 3 0 1 1 18 10 H24 V16 A3 3 0 1 1 24 22 V27 H6 V22 A3 3 0 1 0 6 16 Z" fill="url(#pz)" stroke="#91480a" stroke-width="1.4" stroke-linejoin="round"/>
    </svg>`,

    folder: `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="fld" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#ffe68a"/><stop offset="100%" stop-color="#e3a82b"/></linearGradient>
      </defs>
      <path d="M3 8 Q3 6 5 6 H12 L14.5 9 H27 Q29 9 29 11 V25 Q29 27 27 27 H5 Q3 27 3 25 Z" fill="url(#fld)" stroke="#9e6d14" stroke-width="1.4"/>
      <path d="M4 12 H28" stroke="#fff6cc" stroke-width="1.4"/>
    </svg>`,

    mark: `<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
      <circle cx="12" cy="12" r="9.5" fill="rgba(255,255,255,.22)" stroke="#fff" stroke-width="1.5"/>
      <path d="M4.5 14.5 Q10 10 19.5 13.5 A8.5 8.5 0 0 1 4.5 14.5 Z" fill="#b7f582"/>
      <circle cx="9.2" cy="8.8" r="2.1" fill="#fff"/>
    </svg>`,
  };

  window.DeskIcons = {
    svg(name, size) {
      const s = size || 32;
      const raw = ICONS[name] || ICONS.piece;
      return `<span class="desk-icon" style="width:${s}px;height:${s}px;display:inline-flex;align-items:center;justify-content:center;flex:none">${raw}</span>`;
    },
    names: Object.keys(ICONS),
  };
})();
