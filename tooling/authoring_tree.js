(() => {
    const explorer = document.getElementById('json-explorer');
    const find = selector => explorer.querySelector(selector);
    const byId = name => find(`#json-${name}`);
    const action = name => find(`[data-action="${name}"]`);
    const branches = [];
    const types = new Set();
    const omitted = [];
    const missing = Symbol();
    const guides = new Map();
    let maxDepth = 0;
    let level = 0;
    let selected;
    let selectedDepth = 0;
    const requirementLabels = new Map([
        ['必填 / Required', 'required'],
        ['選填 / Optional', 'optional'],
        ['條件必填 / Conditional', 'conditional'],
        ['擇一 / Choose one', 'choice'],
    ]);

    function listFields(group) {
        const fields = new Map();
        for (const entry of group.querySelectorAll('li')) {
            for (const key of entry.querySelectorAll(':scope > strong > code')) {
                fields.set(key.textContent, entry);
            }
        }
        return fields;
    }

    function readGuide(anchor, path) {
        const group = document.getElementById(anchor).parentElement.nextElementSibling;
        guides.set(path, listFields(group));
        return group;
    }

    const courseGuide = readGuide('course-reference', '$');
    const stageGuide = readGuide('stage-reference', '$.stages[*]');
    const moduleGuide = readGuide('module-reference', '$.modules[*]');
    const stageFields = guides.get('$.stages[*]');
    guides.get('$').set('stages', stageFields.get('stages'));
    stageFields.delete('stages');

    function mountReference(start, end, ...paths) {
        const section = document.createElement('section');
        section.className = 'json-reference';
        section.hidden = true;
        const afterSection = document.getElementById(end).parentElement;
        let element = document.getElementById(start).parentElement;
        while (element && element !== afterSection) {
            const next = element.nextElementSibling;
            section.append(element);
            element = next;
        }
        find('.json-inspector').append(section);
        return {section, paths, node: null};
    }

    const documentsReference = mountReference('documents', 'assets', '$.modules[*].documents');
    const assetsReference = mountReference('assets', 'maintenance', '$.modules[*].assets', '$.course_assets');
    const references = [documentsReference, assetsReference];
    const referencesByPath = new Map(references.flatMap(reference => reference.paths.map(path => [path, reference])));
    guides.set('$.modules[*].documents.student_handbook', listFields(documentsReference.section));
    const assetFields = new Map();
    for (const row of assetsReference.section.querySelectorAll('tbody tr')) {
        for (const key of row.cells[0].querySelectorAll('code')) {
            assetFields.set(key.textContent, row.cells[1]);
        }
    }
    for (const path of assetsReference.paths) guides.set(`${path}[*]`, assetFields);

    function typeOf(value) {
        if (value === null) return 'Null';
        if (Array.isArray(value)) return 'Array';
        const type = typeof value;
        return type[0].toUpperCase() + type.slice(1);
    }

    function select(row, key, depth, definition, activeReference) {
        if (selected) selected.removeAttribute('aria-current');
        row.setAttribute('aria-current', 'true');
        selected = row;
        selectedDepth = depth;
        byId('key').textContent = key;
        const description = byId('description');
        description.previousElementSibling.hidden = description.hidden = !definition;
        description.replaceChildren(...Array.from(definition?.childNodes ?? [], node => node.cloneNode(true)));
        for (const reference of references) reference.section.hidden = reference !== activeReference;
    }

    function renderNode(key, value, depth, guidePath, definition = null, supplied = true, requirement = '') {
        const type = value === missing ? '—' : typeOf(value);
        const entries = type === 'Array' || type === 'Object' ? Object.entries(value) : [];
        const fields = guides.get(guidePath);
        const keys = new Set(entries.map(([name]) => name));
        for (const name of fields?.keys() ?? []) {
            if (!keys.has(name)) entries.push([name, name === 'stages' ? [{}] : missing]);
        }
        const item = document.createElement('li');
        const reference = referencesByPath.get(guidePath);
        if (!supplied && !reference) omitted.push(item);
        const branch = entries.length > 0;
        const control = document.createElement(branch ? 'summary' : 'button');
        if (!branch) control.type = 'button';
        const row = branch ? document.createElement('span') : control;
        row.className = 'json-row';
        const kind = document.createElement('span');
        kind.className = 'json-kind';
        kind.dataset.kind = type;
        kind.textContent = type;
        const preview = document.createElement('code');
        preview.textContent = !supplied ? '範例未填 / Not supplied'
            : type === 'Array' ? '[…]' : type === 'Object' ? '{…}' : JSON.stringify(value);
        row.append(`${key} `);
        if (requirementLabels.has(requirement)) {
            const badge = document.createElement('span');
            badge.className = 'json-requirement';
            badge.dataset.requirement = requirementLabels.get(requirement);
            badge.textContent = requirement;
            row.append(badge, ' ');
        }
        row.append(kind, ' ', preview);
        if (branch) control.append(row);
        const inspect = () => select(control, key, depth, reference ? null : definition, reference);
        if (reference && reference.paths[0] === guidePath && !reference.node) reference.node = {inspect, depth};
        control.addEventListener('click', inspect);
        if (branch) {
            const details = document.createElement('details');
            const list = document.createElement('ul');
            branches.push({details, depth});
            for (const [childKey, childValue] of entries) {
                const isArray = type === 'Array';
                const suffix = isArray ? (supplied ? `[${childKey}]` : '[*]')
                    : /^[A-Za-z_$][\w$]*$/.test(childKey) ? `.${childKey}` : `[${JSON.stringify(childKey)}]`;
                const childGuidePath = guidePath + (isArray ? '[*]' : suffix);
                const field = fields?.get(childKey);
                const childGuide = field
                    ?? (isArray || guidePath === '$.features' ? definition : null);
                const label = field?.querySelector(':scope > strong')?.textContent.split(' · ', 1)[0].trim();
                const childRequirement = label ?? (guidePath === '$.features' || guidePath === '$.modules[*].documents'
                    ? '選填 / Optional' : '');
                list.append(renderNode(
                    isArray ? suffix : childKey, childValue, depth + 1,
                    childGuidePath, childGuide, supplied && keys.has(childKey), childRequirement,
                ).item);
            }
            details.append(control, list);
            item.append(details);
        } else {
            item.append(control);
        }
        maxDepth = Math.max(maxDepth, depth);
        types.add(type);
        return {item, inspect};
    }

    function reveal(depth) {
        level = depth;
        for (const branch of branches) branch.details.open = branch.depth < level;
        if (selectedDepth > level) root.inspect();
        byId('level').textContent = `導覽層級 / Guided level: L${level} / L${maxDepth}`;
        action('previous').disabled = level === 0;
        action('next').disabled = level === maxDepth;
    }

    const root = renderNode('Root', JSON.parse(document.getElementById('json-example').textContent), 0, '$',
        courseGuide.querySelector(':scope > p'));
    const list = document.createElement('ul');
    list.append(root.item);
    find('.json-nodes').append(list);
    for (const type of ['Object', 'Array', 'String', 'Number', 'Boolean', 'Null']) {
        if (!types.has(type)) continue;
        const kind = document.createElement('span');
        kind.dataset.kind = type;
        kind.textContent = type;
        find('.json-legend').append(kind);
    }
    action('previous').addEventListener('click', () => reveal(level - 1));
    action('next').addEventListener('click', () => reveal(level + 1));
    action('expand').addEventListener('click', () => reveal(maxDepth));
    function showMissing(show) {
        byId('show-missing').checked = show;
        for (const item of omitted) item.hidden = !show;
        if (!show && omitted.some(item => item.contains(selected))) root.inspect();
    }
    byId('show-missing').addEventListener('change', event => showMissing(event.target.checked));
    action('reset').addEventListener('click', () => {
        showMissing(false);
        reveal(1);
        root.inspect();
    });
    reveal(1);
    root.inspect();
    showMissing(false);
    for (const group of [courseGuide, stageGuide, moduleGuide]) {
        for (const heading of group.querySelectorAll('summary > [id]')) {
            document.querySelector(`.sidebar a[href="#${heading.id}"]`)?.remove();
        }
        group.hidden = true;
    }
    explorer.hidden = false;

    function revealReference(hash) {
        const target = document.getElementById(hash.slice(1));
        const reference = target && references.find(entry => entry.section.contains(target));
        if (!reference?.node) return null;
        reveal(Math.min(reference.node.depth + 1, maxDepth));
        reference.node.inspect();
        const subsection = target.closest('details');
        if (subsection) subsection.open = true;
        return target;
    }

    document.addEventListener('click', event => {
        const link = event.target.closest('a[href^="#"]');
        if (link) revealReference(link.hash);
    });
    const followReferenceLink = () => revealReference(location.hash)?.scrollIntoView();
    window.addEventListener('hashchange', followReferenceLink);
    followReferenceLink();
})();
