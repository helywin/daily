(() => {
  const root = document.documentElement;
  const mast = document.querySelector('.mast');
  const toggle = mast.querySelector('.theme-toggle');
  const menu = mast.querySelector('.menu');
  const themeColor = document.querySelector('meta[name="theme-color"]');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const system = matchMedia('(prefers-color-scheme: dark)');
  let transition;
  let requested = root.dataset.theme;

  function paint(theme) {
    root.dataset.theme = theme;
    themeColor.content = theme === 'dark' ? '#102023' : '#f2f0e8';
    toggle.title = theme === 'dark' ? '切换到亮色模式' : '切换到暗色模式';
    toggle.setAttribute('aria-label', toggle.title);
  }

  function change(theme) {
    requested = theme;
    transition?.skipTransition();
    if (!document.startViewTransition || motion.matches) {
      paint(theme);
      return;
    }
    root.classList.add('relighting');
    const current = document.startViewTransition(() => paint(requested));
    transition = current;
    // Cancelling an earlier sweep rejects ready even though its update still runs.
    current.ready.catch(() => {});
    current.finished.finally(() => {
      if (transition !== current) return;
      root.classList.remove('relighting');
      transition = null;
    });
  }

  paint(requested);
  toggle.addEventListener('click', () => {
    change(requested === 'dark' ? 'light' : 'dark');
    try { localStorage.setItem('daily-theme', requested); } catch {}
  });
  system.addEventListener('change', () => {
    try { if (localStorage.getItem('daily-theme')) return; } catch {}
    change(system.matches ? 'dark' : 'light');
  });

  function expand(open) {
    mast.classList.toggle('expanded', open);
    menu.setAttribute('aria-expanded', String(open));
  }
  menu.addEventListener('click', event => {
    const open = !mast.classList.contains('expanded');
    expand(open);
    if (open && event.detail === 0) mast.querySelector('nav a').focus();
  });
  document.addEventListener('click', event => {
    if (!mast.contains(event.target)) expand(false);
  });
  mast.addEventListener('keydown', event => {
    if (event.key === 'Escape' && mast.classList.contains('expanded')) {
      expand(false);
      menu.focus();
    }
  });
})();
