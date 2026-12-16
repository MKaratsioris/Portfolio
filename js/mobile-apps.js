const dialogs = document.querySelectorAll('.apps-dialog');
let lastTrigger;
function openCategory(slug, trigger) {
    const dialog = document.getElementById(`${slug}-dialog`);
    if (!dialog) return;
    dialogs.forEach(other => { if (other.open) other.close(); });
    lastTrigger = trigger;
    dialog.showModal();
    document.body.classList.add('dialog-open');
}
document.querySelectorAll('[data-category]').forEach(button => {
    button.addEventListener('click', () => openCategory(button.dataset.category, button));
});
dialogs.forEach(dialog => {
    dialog.querySelector('.dialog-close').addEventListener('click', () => dialog.close());
    let backdropPress = false;
    dialog.addEventListener('pointerdown', event => { backdropPress = event.target === dialog; });
    dialog.addEventListener('click', event => {
        if (backdropPress && event.target === dialog) dialog.close();
        backdropPress = false;
    });
    dialog.addEventListener('close', () => {
        document.body.classList.remove('dialog-open');
        if (location.hash) history.replaceState(null, '', location.pathname + location.search);
        lastTrigger?.focus();
    });
});
function openFromHash() {
    const slug = location.hash.slice(1);
    const trigger = Array.from(document.querySelectorAll('[data-category]')).find(button => button.dataset.category === slug);
    if (trigger) openCategory(slug, trigger);
}
window.addEventListener('hashchange', openFromHash);
openFromHash();
