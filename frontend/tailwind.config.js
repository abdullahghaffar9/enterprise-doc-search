const v = (name) => `var(--${name})`;

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: { desk: v('desk'), sheet: v('sheet'), ink: v('ink'), mute: v('mute'), line: v('line'), deep: v('deep'), onDeep: v('on-deep'), marker: '#ffe14d', onMarker: '#17211c', wrong: v('wrong') },
      fontFamily: { sans: ['"Atkinson Hyperlegible"', 'system-ui', 'sans-serif'], page: ['Literata', 'Georgia', 'serif'] },
    },
  },
};
