export function observeLiveRegion(region) {
  const writes = [];
  const observer = new MutationObserver((mutations) => {
    writes.push({
      text: region.textContent.trim(),
      time: performance.now(),
      mutations: mutations.length
    });
  });
  observer.observe(region, { childList: true, subtree: true, characterData: true });
  return { writes, disconnect: () => observer.disconnect() };
}
