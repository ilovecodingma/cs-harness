const WORKOUTS = [{ id: 1, title: '런지', file: 'lunge.mp4' }, { id: 2, title: '요가', file: 'yoga.mp4' }];
let current = null;
let playing = false;
let elapsed = 0;
const player = document.getElementById('player');

function renderList(items) {
  const ul = document.getElementById('list');
  ul.innerHTML = items.map(w => `<li data-id="${w.id}">${w.title}</li>`).join('');
  ul.querySelectorAll('li').forEach(li => li.addEventListener('click', onPick));
}

function onPick(ev) {
  const w = WORKOUTS.find(x => x.id === Number(ev.currentTarget.dataset.id));
  selectWorkout(w);
}

function selectWorkout(workout) {
  current = workout;
  player.src = 'videos/' + workout.file;
  document.querySelectorAll('li').forEach(li => li.classList.toggle('on', Number(li.dataset.id) === workout.id));
  player.play();
  playing = true;
}

function updateProgress() {
  const pct = player.duration ? (player.currentTime / player.duration) * 100 : 0;
  document.getElementById('fill').style.width = pct.toFixed(1) + '%';
  document.getElementById('time').textContent = Math.floor(player.currentTime) + '초';
}

player.addEventListener('timeupdate', updateProgress);
document.getElementById('toggle').addEventListener('click', function toggle() { if (player.paused) { player.play(); playing = true; } else { player.pause(); playing = false; } });
renderList(WORKOUTS);

function tickTimer() { elapsed += 1; document.getElementById('time').dataset.elapsed = elapsed; }
setInterval(tickTimer, 1000);
