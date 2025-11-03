document.addEventListener('DOMContentLoaded', () => {
  // theme toggle
  const themeBtn = document.getElementById('theme-toggle');
  const stored = localStorage.getItem('theme') || 'light';
  if (stored==='dark') document.body.classList.add('dark');
  themeBtn && themeBtn.addEventListener('click', () => {
    document.body.classList.toggle('dark');
    localStorage.setItem('theme', document.body.classList.contains('dark') ? 'dark' : 'light');
  });

  // quick filter buttons
  document.querySelectorAll('.quick-filter').forEach(btn => {
    btn.addEventListener('click', () => {
      const p = btn.dataset.priority;
      const s = btn.dataset.status;
      const list = document.getElementById('taskList');
      Array.from(list.children).forEach(item => {
        let match = true;
        if (p) match = item.dataset.priority === p;
        if (s) match = match && item.dataset.status === s;
        item.style.display = match ? '' : 'none';
      });
    });
  });

  // clear filters
  document.getElementById('clearFilters')?.addEventListener('click', () => {
    const list = document.getElementById('taskList');
    Array.from(list.children).forEach(i => i.style.display = '');
  });

  // search box
  const searchInput = document.getElementById('searchInput');
  searchInput && searchInput.addEventListener('input', () => {
    const q = searchInput.value.toLowerCase();
    const list = document.getElementById('taskList');
    Array.from(list.children).forEach(item => {
      const text = item.innerText.toLowerCase();
      item.style.display = text.includes(q) ? '' : 'none';
    });
  });

  // Export PDF via html2canvas + jsPDF
  const exportBtn = document.getElementById('exportPdfBtn');
  const exportSmall = document.getElementById('exportPdfSmall');
  const exportFunc = async () => {
    const el = document.querySelector('.container');
    if (!el) return;
    const canvas = await html2canvas(el, {scale:1.4, useCORS:true});
    const img = canvas.toDataURL('image/jpeg', 0.9);
    const { jsPDF } = window.jspdf;
    const pdf = new jsPDF('p','mm','a4');
    const w = pdf.internal.pageSize.getWidth();
    const h = (canvas.height * w) / canvas.width;
    pdf.addImage(img, 'JPEG', 0, 0, w, h);
    pdf.save('todo_snapshot.pdf');
  };
  exportBtn && exportBtn.addEventListener('click', exportFunc);
  exportSmall && exportSmall.addEventListener('click', exportFunc);

  // Sortable (drag drop reorder) — purely client-side reordering
  const el = document.getElementById('taskList');
  if (el) {
    new Sortable(el, {
      animation: 150,
      ghostClass: 'sortable-ghost'
      // server-side order saving can be added later via AJAX
    });
  }

  // init toasts close after 3s
  setTimeout(()=> {
    document.querySelectorAll('#flash-wrap .toast').forEach(t=> t.remove());
  }, 3500);
});
