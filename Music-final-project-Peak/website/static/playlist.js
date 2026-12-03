(() => {
    const playAllButton = document.querySelector('[data-play-all-button]');
    const shuffleButton = document.querySelector('[data-shuffle-button]');
    const previousButton = document.querySelector('[data-previous-button]');
    const nextButton = document.querySelector('[data-next-button]');
    const stopButton = document.querySelector('[data-stop-button]');
    const repeatButton = document.querySelector('[data-repeat-button]');
    const currentLabel = document.querySelector('[data-current-track]');
    const status = document.querySelector('[data-playback-status]');
    const queueList = document.querySelector('[data-queue-list]');
    const queueEmpty = document.querySelector('[data-queue-empty]');
    const tracks = Array.from(document.querySelectorAll('[data-playlist-track]'));

    if (
        !playAllButton || !shuffleButton || !previousButton || !nextButton ||
        !stopButton || !repeatButton || !currentLabel || !status || !queueList || !queueEmpty
    ) {
        return;
    }

    let queue = [];
    let queueIndex = -1;
    let currentTrack = null;
    let playbackMode = null;
    let repeatMode = 'off';

    function updateQueue() {
        currentLabel.textContent = currentTrack ? currentTrack.dataset.trackTitle : 'Nothing';
        const upcoming = queue.slice(queueIndex + 1);
        if (repeatMode === 'one' && currentTrack) {
            upcoming.unshift(currentTrack);
        } else if (repeatMode === 'all' && queue.length > 0) {
            upcoming.push(...queue.slice(0, queueIndex + 1));
        }

        queueList.replaceChildren();
        upcoming.forEach((track) => {
            const item = document.createElement('li');
            item.textContent = track.dataset.trackTitle;
            queueList.appendChild(item);
        });
        queueEmpty.hidden = upcoming.length > 0;
        if (upcoming.length === 0) {
            if (currentTrack) {
                queueEmpty.textContent = 'No tracks left in the queue.';
            } else if (tracks.length === 0) {
                queueEmpty.textContent = 'This playlist has no playable tracks.';
            } else {
                queueEmpty.textContent = 'Start playback to fill the queue.';
            }
        }
        previousButton.disabled = !currentTrack;
        nextButton.disabled = !currentTrack;
        stopButton.disabled = !currentTrack;
    }

    function stopPlaylist(message) {
        if (currentTrack) {
            currentTrack.pause();
        }
        queue = [];
        queueIndex = -1;
        currentTrack = null;
        playbackMode = null;
        shuffleButton.textContent = 'Shuffle play';
        shuffleButton.setAttribute('aria-pressed', 'false');
        status.textContent = message;
        updateQueue();
    }

    function finishPlaylist() {
        queue = [];
        queueIndex = -1;
        currentTrack = null;
        playbackMode = null;
        shuffleButton.textContent = 'Shuffle play';
        shuffleButton.setAttribute('aria-pressed', 'false');
        status.textContent = 'Playlist finished.';
        updateQueue();
    }

    function playTrackAt(index) {
        if (index < 0 || index >= queue.length) {
            return;
        }

        const nextTrack = queue[index];
        tracks.forEach((track) => {
            if (track !== nextTrack) {
                track.pause();
            }
        });
        currentTrack = nextTrack;
        queueIndex = index;
        updateQueue();

        if (nextTrack.readyState > 0) {
            nextTrack.currentTime = 0;
        }
        const playback = nextTrack.play();
        if (playback && typeof playback.catch === 'function') {
            playback.catch(() => {
                if (currentTrack === nextTrack) {
                    stopPlaylist('Playback could not start. Press play on a track, then try again.');
                }
            });
        }
    }

    function shuffledTracks() {
        const shuffled = tracks.slice();
        for (let index = shuffled.length - 1; index > 0; index -= 1) {
            const randomIndex = Math.floor(Math.random() * (index + 1));
            [shuffled[index], shuffled[randomIndex]] = [shuffled[randomIndex], shuffled[index]];
        }
        return shuffled;
    }

    function startPlaylist(shuffle) {
        if (tracks.length === 0) {
            status.textContent = 'There are no playable tracks in this playlist.';
            return;
        }

        if (currentTrack) {
            currentTrack.pause();
        }
        queue = shuffle ? shuffledTracks() : tracks.slice();
        queueIndex = -1;
        playbackMode = shuffle ? 'shuffle' : 'normal';
        shuffleButton.textContent = shuffle ? 'Stop shuffle' : 'Shuffle play';
        shuffleButton.setAttribute('aria-pressed', shuffle ? 'true' : 'false');
        status.textContent = shuffle ? 'Shuffle is playing.' : 'Playlist is playing.';
        playTrackAt(0);
    }

    function advanceAfterTrack() {
        if (repeatMode === 'one') {
            playTrackAt(queueIndex);
        } else if (queueIndex + 1 < queue.length) {
            playTrackAt(queueIndex + 1);
        } else if (repeatMode === 'all') {
            playTrackAt(0);
        } else {
            finishPlaylist();
        }
    }

    function updateRepeatButton() {
        const labels = { off: 'Off', one: 'One', all: 'All' };
        repeatButton.textContent = `Repeat: ${labels[repeatMode]}`;
        repeatButton.dataset.repeatMode = repeatMode;
        repeatButton.setAttribute('aria-label', `Repeat mode: ${labels[repeatMode].toLowerCase()}`);
        repeatButton.setAttribute('aria-pressed', repeatMode === 'off' ? 'false' : 'true');
        updateQueue();
    }

    playAllButton.addEventListener('click', () => startPlaylist(false));
    shuffleButton.addEventListener('click', () => {
        if (playbackMode === 'shuffle' && currentTrack) {
            stopPlaylist('Shuffle stopped.');
        } else {
            startPlaylist(true);
        }
    });
    stopButton.addEventListener('click', () => stopPlaylist('Playback stopped.'));
    nextButton.addEventListener('click', () => {
        if (queueIndex + 1 < queue.length) {
            playTrackAt(queueIndex + 1);
        } else if (repeatMode === 'all' && queue.length > 0) {
            playTrackAt(0);
        } else {
            finishPlaylist();
        }
    });
    previousButton.addEventListener('click', () => {
        if (!currentTrack) {
            return;
        }
        if (currentTrack.currentTime > 3) {
            playTrackAt(queueIndex);
        } else if (queueIndex > 0) {
            playTrackAt(queueIndex - 1);
        } else if (repeatMode === 'all' && queue.length > 0) {
            playTrackAt(queue.length - 1);
        } else {
            playTrackAt(queueIndex);
        }
    });
    repeatButton.addEventListener('click', () => {
        repeatMode = repeatMode === 'off' ? 'one' : repeatMode === 'one' ? 'all' : 'off';
        updateRepeatButton();
    });

    tracks.forEach((track) => {
        track.addEventListener('ended', () => {
            if (currentTrack === track) {
                advanceAfterTrack();
            }
        });

        track.addEventListener('error', () => {
            if (currentTrack === track) {
                status.textContent = 'A track could not be played. Skipping to the next one.';
                if (queueIndex + 1 < queue.length) {
                    playTrackAt(queueIndex + 1);
                } else if (repeatMode === 'all' && queue.length > 0) {
                    playTrackAt(0);
                } else {
                    finishPlaylist();
                }
            }
        });

        track.addEventListener('play', () => {
            if (currentTrack === track) {
                return;
            }
            if (currentTrack) {
                currentTrack.pause();
            }
            const queuedIndex = queue.indexOf(track);
            if (queuedIndex === -1) {
                queue = tracks.slice();
                playbackMode = 'normal';
                shuffleButton.textContent = 'Shuffle play';
                shuffleButton.setAttribute('aria-pressed', 'false');
            } else if (!playbackMode) {
                playbackMode = 'normal';
            }
            currentTrack = track;
            queueIndex = queue.indexOf(track);
            status.textContent = 'Playing selected track.';
            updateQueue();
        });
    });

    const hasPlayableTracks = tracks.length > 0;
    playAllButton.disabled = !hasPlayableTracks;
    shuffleButton.disabled = !hasPlayableTracks;
    repeatButton.disabled = !hasPlayableTracks;
    updateRepeatButton();
})();
