(function(){
  const toggle = document.getElementById('themeToggle');
  const body = document.body;
  const nav = document.getElementById('mainNav');
  function applyDark(dark){
    if(dark){ body.classList.add('dark-theme'); body.classList.remove('light-theme'); body.classList.add('dark-mode'); localStorage.setItem('dark','1'); }
    else { body.classList.remove('dark-theme'); body.classList.add('light-theme'); body.classList.remove('dark-mode'); localStorage.setItem('dark','0'); }
    if(body.classList.contains('dark-theme')){ if(nav) nav.className='navbar navbar-expand-lg navbar-dark bg-dark shadow-sm mb-3'; }
    else{ if(nav) nav.className='navbar navbar-expand-lg navbar-light bg-white shadow-sm mb-3'; }
  }
  if(toggle){ toggle.addEventListener('click', ()=>{ const cur = localStorage.getItem('dark') === '1'; applyDark(!cur); }); }
  (function init(){ const stored = localStorage.getItem('dark'); if(stored === '1') applyDark(true); else if(stored === '0') applyDark(false); else { if(body.classList.contains('dark-theme')||body.classList.contains('dark-mode')) applyDark(true); else applyDark(false); } })();
})();

function showToast(message, type='success'){ const container=document.getElementById('toastContainer'); if(!container) return; const el=document.createElement('div'); el.className='toast align-items-center text-bg-'+(type==='success'?'success':'danger')+' border-0'; el.innerHTML=`<div class="d-flex"><div class="toast-body">${message}</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`; container.appendChild(el); new bootstrap.Toast(el,{delay:3500}).show(); }
