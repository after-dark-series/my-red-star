'use strict';
let objectLibraryPath = '';
function objectLibraryPicker(title, onSelect) {
  const dialog = document.createElement('dialog'); dialog.className = 'object-library';
  const header = document.createElement('header');
  const heading = document.createElement('h2'); heading.textContent = title;
  const close = document.createElement('button'); close.type = 'button'; close.textContent = 'Zavřít';
  header.append(heading, close);
  const navigation = document.createElement('nav'); navigation.setAttribute('aria-label', 'Složky Objects');
  const path = document.createElement('strong');
  const grid = document.createElement('div'); grid.className = 'object-library-grid';
  const status = document.createElement('p'); status.setAttribute('role', 'status');
  const add = document.createElement('button'); add.type = 'button'; add.className = 'primary';
  add.textContent = title; add.disabled = true;
  const library=document.createElement('a');library.textContent='Otevřít knihovnu Objects ↗';
  library.href='/'+(document.body.dataset.profile || 'mac')+'/objects';library.target='_blank';library.rel='noopener';
  dialog.append(header, navigation, path, grid, status, add, library); document.body.append(dialog);
  let selected, busy = false, sequence = 0;
  async function browse(folder) {
    const version = ++sequence; selected = null; add.disabled = true; status.textContent = 'Načítám Objects…';
    try {
      const response = await fetch('/objects/library?' + new URLSearchParams({path:folder}));
      const data = await response.json();
      if (!response.ok) throw new Error(data.error?.message || data.error || data.detail);
      if (version !== sequence || !dialog.open) return;
      objectLibraryPath = data.path; navigation.replaceChildren(); grid.replaceChildren();
      library.href='/'+(document.body.dataset.profile || 'mac')+'/objects?'+new URLSearchParams({path:data.path});
      path.textContent = 'Objects' + (data.path ? '/' + data.path : '');
      for (const [label, target] of [['Objects',''], ...(data.parent === null ? [] : [['↑ O složku výš',data.parent]])]) {
        const button = document.createElement('button'); button.type = 'button'; button.textContent = label;
        button.addEventListener('click', () => { if (!busy) browse(target); }); navigation.append(button);
      }
      for (const entry of data.entries) {
        const button = document.createElement('button'); button.type = 'button'; button.className = 'object-library-item';
        const label = document.createElement('span'); label.textContent = entry.kind === 'folder' ? '📁 ' + entry.name : entry.name;
        if (entry.kind === 'image') {
          const image = document.createElement('img'); image.alt = entry.name; image.loading = 'lazy';
          image.src = '/objects/library/image?' + new URLSearchParams({image:entry.image}); button.append(image);
          button.setAttribute('aria-pressed','false');
        }
        button.append(label); grid.append(button);
        button.addEventListener('click', () => {
          if (busy) return;
          if (entry.kind === 'folder') { browse(entry.path); return; }
          selected = entry.image; add.disabled = false; status.textContent = entry.name;
          library.href='/'+(document.body.dataset.profile || 'mac')+'/objects?'+new URLSearchParams({path:data.path,image:entry.image});
          for (const item of grid.querySelectorAll('[aria-pressed]')) item.setAttribute('aria-pressed',String(item === button));
        });
      }
      status.textContent = data.entries.length ? 'Otevři složku a vyber obrázek.' : 'Tato složka je prázdná.';
    } catch (error) { if (version === sequence) status.textContent = error.message; }
  }
  close.addEventListener('click', () => { if (!busy) dialog.close(); });
  dialog.addEventListener('cancel', event => { if (busy) event.preventDefault(); });
  dialog.addEventListener('close', () => { sequence++; dialog.remove(); });
  add.addEventListener('click', async () => {
    if (!selected || busy) return;
    busy = true; add.disabled = close.disabled = true; status.textContent = 'Přidávám do XML…';
    try { await onSelect(selected); dialog.close(); }
    catch (error) { status.textContent = error.message; }
    finally { busy = false; add.disabled = close.disabled = false; }
  });
  dialog.showModal(); browse(objectLibraryPath);
}
