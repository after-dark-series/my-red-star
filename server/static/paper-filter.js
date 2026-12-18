'use strict';
// One book-wide preference also applies to exports and subsequent pages.
{
  const control=document.querySelector('[data-paper-filter]');
  const label=control?.closest('label'), status=document.querySelector('.paper-filter-status');
  let state, busy=false;
  async function read(response) {
    const data=await response.json();
    if (!response.ok) throw new Error(data.error?.message || data.detail || 'Filtr se nepodařilo uložit.');
    return data;
  }
  function show() {control.checked=state.enabled;control.disabled=busy;}
  async function load() {state=await read(await fetch('/paper-filter'));label.hidden=false;show();}
  if(control && document.querySelector('[data-reader-page]')) {
    label.title='Společný filtr celého komiksu, včetně exportu';
    control.addEventListener('change',async()=>{
      const enabled=control.checked;
      const check=new Event('window-render-opening',{cancelable:true});document.dispatchEvent(check);
      if(busy || check.defaultPrevented) {show();return;}
      busy=true;show();status.hidden=false;status.textContent='Ukládám filtr…';
      try {
        state=await read(await fetch('/paper-filter',{method:'PATCH',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({revision:state.revision,enabled})}));
        window.location.reload();
      } catch(error) {
        status.textContent=error.message;busy=false;
        await load().catch(()=>{control.disabled=true;});
      }
    });
    load().catch(error=>{status.hidden=false;status.textContent=error.message;});
  }
}
