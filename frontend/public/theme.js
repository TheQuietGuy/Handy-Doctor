// Runs before the first paint, so a saved theme never flashes.
try {
  const t = localStorage.getItem('hd-theme')
  if (t) document.documentElement.dataset.theme = t
} catch {}
