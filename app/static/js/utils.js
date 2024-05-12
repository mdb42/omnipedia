// utils.js

export function throttle(callback, delay) {
    let last = 0;
    return function (...args) {
        const now = new Date().getTime();
        if (now - last >= delay) {
            last = now;
            callback(...args);
        }
    };
}

export function debounce(callback, delay) {
    let timer;
    return function (...args) {
        clearTimeout(timer);
        timer = setTimeout(() => {
            callback(...args);
        }, delay);
    };
}

// You can add more utility functions here and export them in a similar manner
