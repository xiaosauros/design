const tasks = [
  { title: '整理下周评审材料', done: false },
  { title: '核对发布清单', done: false },
  { title: '确认需求范围', done: true },
];
const taskList = document.querySelector('#tasks');
const empty = document.querySelector('#empty');
const update = document.querySelector('#update');
const filters = [...document.querySelectorAll('[data-filter]')];
const addTask = document.querySelector('#add-task');
const dialog = document.querySelector('#task-dialog');
const form = document.querySelector('#task-form');
const nameInput = document.querySelector('#task-name');
const nameError = document.querySelector('#name-error');

let filter = 'all';

function renderTasks(focusTask) {
  const visible = tasks.filter((task) => filter === 'all' || task.done === (filter === 'done'));
  taskList.replaceChildren();
  empty.hidden = visible.length > 0;
  let nextFocus;
  for (const task of visible) {
    const row = document.createElement('li');
    row.className = 'task-row';
    const title = document.createElement('span');
    title.className = 'task-name';
    title.textContent = task.title;
    const status = document.createElement('span');
    status.className = task.done ? 'task-label done' : 'task-label';
    status.textContent = task.done ? '已完成' : '待完成';
    const action = document.createElement('button');
    action.type = 'button';
    action.className = 'btn btn-ghost';
    action.textContent = task.done ? '重新打开' : '标为完成';
    action.setAttribute('aria-label', `${action.textContent} ${task.title}`);
    action.addEventListener('click', () => {
      task.done = !task.done;
      renderTasks(task);
      update.textContent = `${task.title} · ${task.done ? '已完成' : '待完成'}`;
    });
    if (task === focusTask) nextFocus = action;
    row.append(title, status, action);
    taskList.append(row);
  }
  if (focusTask) (nextFocus ?? filters.find((button) => button.dataset.filter === filter)).focus();
}

function setFilter(value) {
  filter = value;
  for (const button of filters) button.setAttribute('aria-pressed', String(button.dataset.filter === filter));
  renderTasks();
}

function clearError() {
  nameInput.removeAttribute('aria-invalid');
  nameError.textContent = '';
}

for (const button of filters) {
  button.addEventListener('click', () => setFilter(button.dataset.filter));
}
addTask.addEventListener('click', () => {
  form.reset();
  clearError();
  dialog.showModal();
});
function closeDialog() {
  dialog.close();
  addTask.focus();
}

document.querySelector('#cancel-task').addEventListener('click', closeDialog);
dialog.addEventListener('cancel', (event) => {
  event.preventDefault();
  closeDialog();
});
nameInput.addEventListener('input', clearError);
form.addEventListener('submit', (event) => {
  event.preventDefault();
  const title = nameInput.value.trim();
  if (!title) {
    nameInput.setAttribute('aria-invalid', 'true');
    nameError.textContent = '请输入任务名称。';
    nameInput.focus();
    return;
  }
  tasks.unshift({ title, done: false });
  setFilter(filter === 'done' ? 'open' : filter);
  update.textContent = `已添加 ${title}`;
  closeDialog();
});

renderTasks();
