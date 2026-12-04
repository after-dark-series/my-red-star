export function createExportPage({doc = document, request = fetch, objectURLs = URL, moduleURL = import.meta.url} = {}) {
  const get = id => doc.getElementById(id);
  const from = get('export-from'), to = get('export-to'), fields = get('export-fields');
  let pages = [], windows = [], mode = 'pages', format = 'pdf', busy = false, downloadURL;
  let jobs = [], polling, jobsLoading = false, stopped = false, indexLocked = false, jobsRevision = 0;
  const later = (callback, delay) => doc.defaultView.setTimeout(callback, delay);
  const cancel = timer => doc.defaultView.clearTimeout(timer);
  const entries = () => mode === 'windows' ? windows : pages;
  const value = item => String(mode === 'windows' ? item.id : item.number);
  get('export-unit').value = mode;
  get('export-format').value = format;
  const formatLabel = () => format.toUpperCase();

  function message(text = '', error = false) {
    get('export-feedback').textContent = text;
    get('export-feedback').classList.toggle('error', error);
  }

  function clearDownload() {
    get('export-result').hidden = true;
    get('export-link').removeAttribute('href');
    if (downloadURL) objectURLs.revokeObjectURL(downloadURL);
    downloadURL = undefined;
  }

  function selection() {
    const items = entries();
    const first = items.findIndex(item => value(item) === from.value);
    const last = items.findIndex(item => value(item) === to.value);
    return {first, last, valid:first >= 0 && last >= first, items};
  }

  function populate(previous) {
    const items = entries();
    for (const select of [from, to]) {
      select.replaceChildren();
      for (const item of items) {
        const option = doc.createElement('option');
        option.value = value(item);
        option.textContent = item.title;
        select.append(option);
      }
    }
    from.value = items.some(item => value(item) === previous?.from) ? previous.from : items[0] ? value(items[0]) : '';
    to.value = items.some(item => value(item) === previous?.to) ? previous.to : items.at(-1) ? value(items.at(-1)) : '';
  }

  function updateRange() {
    const {first, last, valid, items} = selection();
    const byWindow = mode === 'windows';
    const label = byWindow ? 'oken' : 'stránek';
    get('export-unit').disabled = format === 'pdf';
    get('export-range-title').textContent = `Rozsah ${label}`;
    get('export-selection-title').textContent = byWindow ? 'Vybraná okna' : 'Vybrané stránky';
    get('export-from-label').textContent = byWindow ? 'Od okna' : 'Od stránky';
    get('export-to-label').textContent = byWindow ? 'Do okna' : 'Do stránky';
    get('export-range-help').textContent = byWindow
      ? 'Obě zvolená okna budou zahrnutá. Pro jediné okno zvol stejný začátek a konec. Rozsah může přecházet mezi stránkami.'
      : 'Obě zvolené stránky budou zahrnuté. Pro jednu stránku zvol stejný začátek a konec.'
        + (format === 'pdf' ? ' PDF obsahuje celé kreslené stránky.' : '');
    to.setCustomValidity(items.length && !valid ? 'Konec rozsahu musí být stejný nebo pozdější než začátek.' : '');
    get('export-download').disabled = busy || !valid || (format === 'pdf' && jobs.some(job => job.status === 'running'));
    const note = get('export-range-note');
    note.classList.toggle('error', items.length > 0 && !valid);
    note.textContent = valid ? `${last - first + 1} z ${items.length} ${label} · včetně obou hranic`
      : items.length ? 'Vyber platný rozsah v pořadí knihy.' : byWindow ? 'Zatím nejsou připravená žádná okna.' : 'Stránky zatím nejsou načtené.';
    const list = get('export-selection');
    list.replaceChildren();
    if (valid) for (const item of items.slice(first, last + 1)) {
      const row = doc.createElement('li');
      row.textContent = item.title;
      list.append(row);
    }
  }

  function setBusy(value) {
    busy = value;
    fields.disabled = value || !pages.length;
    get('export-refresh').disabled = value;
    get('export-form').setAttribute('aria-busy', String(value));
    get('export-download').textContent = value && pages.length ? `Připravuji ${formatLabel()}…`
      : format === 'pdf' ? 'Vytvořit aktuální PDF' : 'Stáhnout TXT';
    get('export-link').textContent = `Stáhnout připravený ${formatLabel()}`;
    updateRange();
  }

  async function check(response) {
    if (response.ok) return response;
    const data = await response.json().catch(() => ({}));
    const error = new Error((typeof data.error === 'string' ? data.error : data.error?.message)
      || data.detail || `Požadavek selhal (${response.status}). Zkus to znovu.`);
    error.status = response.status;
    throw error;
  }

  function renderJobs() {
    const list = get('export-jobs');
    const existing = new Map([...list.children].map(row => [row.dataset.jobId, row]));
    let previous;
    const latest = jobs[0];
    // Only the latest preparation can be offered; an outdated artifact never
    // becomes a fallback when a newer preparation fails or the book changes.
    const visible = latest && (latest.status !== 'ready' || latest.current === true) ? [latest] : [];
    for (const job of visible) {
      const old = existing.get(job.id);
      existing.delete(job.id);
      const snapshot = JSON.stringify(job);
      if (old?.jobSnapshot === snapshot) {previous = old; continue;}
      const row = doc.createElement('article');
      row.jobSnapshot = snapshot;
      row.className = 'export-job';
      row.dataset.jobId = job.id;
      row.dataset.status = job.status;
      const title = doc.createElement('h3');
      title.textContent = `Stránky ${job.options.page_from}–${job.options.page_to}`;
      const date = doc.createElement('p');
      date.className = 'caption';
      date.textContent = `Vytvořeno ${new Date(job.created).toLocaleString('cs-CZ')}`;
      const status = doc.createElement('p');
      if (job.status === 'running') {
        status.textContent = `${job.message} ${job.completed} z ${job.total} stránek. Můžeš odejít, příprava pokračuje na pozadí.`;
        const progress = doc.createElement('progress');
        progress.max = job.total || 1;
        progress.value = job.completed;
        progress.setAttribute('aria-label', `Příprava PDF: ${job.completed} z ${job.total} stránek`);
        row.append(progress);
      } else if (job.status === 'ready') {
        status.textContent = `Aktuální PDF je připravené ke stažení · ${new Intl.NumberFormat('cs-CZ', {maximumFractionDigits:1}).format(job.size / 1024)} kB`;
        const link = doc.createElement('a');
        link.className = 'export-download-link';
        link.href = job.download_url;
        link.download = job.filename;
        link.textContent = 'Stáhnout aktuální PDF';
        row.append(link);
      } else {
        status.textContent = `PDF se nepodařilo připravit. ${job.error} Vyber rozsah a použij Vytvořit aktuální PDF.`;
        status.className = 'error';
      }
      row.prepend(title, date, status);
      if (old) old.replaceWith(row);
      else if (previous) previous.after(row);
      else list.prepend(row);
      previous = row;
    }
    for (const row of existing.values()) row.remove();
    get('export-jobs-feedback').textContent = visible.length ? '' : 'Aktuální PDF zatím není připravené. Použij Vytvořit aktuální PDF nahoře.';
    updateRange();
  }

  async function loadJobs() {
    if (jobsLoading || stopped) return;
    jobsLoading = true;
    const revision = jobsRevision;
    cancel(polling);
    try {
      const response = await check(await request(new URL('/export/pdf/jobs', moduleURL), {cache:'no-store'}));
      const data = await response.json();
      if (revision !== jobsRevision) return;
      jobs = data.jobs;
      renderJobs();
      // The index can be temporarily locked by the renderer. Retry it after
      // completion so returning during preparation never leaves an empty form.
      if (indexLocked && !busy && !jobs.some(job => job.status === 'running')) void load();
    } catch (error) {
      get('export-jobs-feedback').textContent = `Stav PDF se nepodařilo načíst. ${error.message} Příprava na serveru pokračuje; zkus obnovit stav.`;
    } finally {
      jobsLoading = false;
      if (!stopped) polling = later(() => void loadJobs(), 2000);
    }
  }

  async function load() {
    if (busy) return;
    const previous = {from:from.value, to:to.value};
    clearDownload(); setBusy(true); message('Načítám stránky a okna…');
    try {
      const response = await check(await request(new URL('/export/index', moduleURL), {cache:'no-store'}));
      const data = await response.json();
      if (!Array.isArray(data.pages) || !data.pages.length || !Array.isArray(data.windows)) throw new Error('Zatím nejsou připravené žádné stránky.');
      pages = data.pages; windows = data.windows; indexLocked = false;
      populate(previous); message();
    } catch (error) {
      pages = []; windows = []; populate(); indexLocked = error.status === 409;
      message(`Seznam se nepodařilo načíst. ${error.message}`, true);
    } finally {setBusy(false);}
  }

  async function download() {
    const {first, last, valid, items} = selection();
    if (busy || !valid) return;
    const byWindow = mode === 'windows';
    const start = byWindow ? items[first].id : items[first].number;
    const end = byWindow ? items[last].id : items[last].number;
    const options = byWindow ? {window_from:start, window_to:end}
      : first === 0 && last === items.length - 1 ? {} : {page_from:start, page_to:end};
    if (format === 'pdf') {
      setBusy(true); message('Spouštím přípravu PDF na pozadí…');
      try {
        const response = await check(await request(new URL('/export/pdf/jobs', moduleURL), {
          method:'POST', cache:'no-store', headers:{'Content-Type':'application/json'}, body:JSON.stringify(options),
        }));
        const job = await response.json();
        jobsRevision++;
        jobs = [job, ...jobs.filter(item => item.id !== job.id)].slice(0, 10);
        renderJobs();
        get('export-jobs-title').scrollIntoView({block:'start', behavior:'smooth'});
        message('Průběh a hotové PDF najdeš v panelu Aktuální PDF. Můžeš odejít a vrátit se později.');
      } catch (error) {
        message(`Spuštění PDF se nepodařilo potvrdit. ${error.message} Zkontroluj stav v panelu Aktuální PDF.`, true);
        void loadJobs();
      } finally {setBusy(false);}
      return;
    }
    clearDownload(); setBusy(true); message('Připravuji TXT aktuálního scénáře…');
    try {
      const response = await check(await request(new URL('/export/txt/download', moduleURL), {
        method:'POST', cache:'no-store', headers:{'Content-Type':'application/json', Accept:'text/plain'},
        body:JSON.stringify(options),
      }));
      if (!response.headers.get('Content-Type')?.startsWith('text/plain')) throw new Error('Server nevrátil soubor TXT.');
      const blob = await response.blob();
      downloadURL = objectURLs.createObjectURL(blob);
      const link = get('export-link');
      link.href = downloadURL;
      link.download = `my-red-star-${byWindow ? 'okna' : 'stranky'}-${start}-${end}.txt`;
      get('export-detail').textContent = `${byWindow ? 'Okna' : 'Stránky'} ${start}–${end} · ${new Intl.NumberFormat('cs-CZ', {maximumFractionDigits:1}).format(blob.size / 1024)} kB · TXT / UTF-8`;
      get('export-result').hidden = false;
      message(`${formatLabel()} je připravený ke stažení.`);
      link.click();
    } catch (error) {
      message(`${formatLabel()} se nepodařilo připravit. ${error.message}`, true);
    } finally {setBusy(false);}
  }

  for (const select of [from, to]) select.addEventListener('change', () => {clearDownload(); message(); updateRange();});
  get('export-unit').addEventListener('change', () => {
    if (busy) return;
    mode = get('export-unit').value === 'windows' ? 'windows' : 'pages';
    populate(); clearDownload(); message(); updateRange();
  });
  get('export-format').addEventListener('change', () => {
    if (busy) return;
    const previous = {from:from.value, to:to.value};
    format = get('export-format').value === 'pdf' ? 'pdf' : 'txt';
    if (format === 'pdf' && mode === 'windows') {
      mode = 'pages'; get('export-unit').value = mode; populate();
    } else populate(previous);
    clearDownload(); message(); setBusy(false);
  });
  get('export-all').addEventListener('click', () => {populate(); clearDownload(); message(); updateRange();});
  get('export-refresh').addEventListener('click', () => void load());
  get('export-jobs-refresh').addEventListener('click', () => void loadJobs());
  get('export-form').addEventListener('submit', event => {event.preventDefault(); void download();});
  doc.defaultView.addEventListener('pagehide', () => {stopped = true; cancel(polling);});
  doc.defaultView.addEventListener('pageshow', () => {if (stopped) {stopped = false; void loadJobs();}});
  return {ready:Promise.all([load(), loadJobs()]), load, download};
}

if (typeof document !== 'undefined' && document.querySelector('[data-text-export]')) createExportPage();
