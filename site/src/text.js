// Words that change with the key or the note. The rest is in index.html and zh/index.html.
const TEXT = {
  en: {
    key: (k, d) => `Dizi in ${k}: ${d.length} mm long, bore ${d.bore.toFixed(2)} mm. With all holes closed it sounds ${d.notes[0].name}.`,
    still: k => `The dizi in ${k}, seen from the front`,
    note: n => `${n.degree} is ${n.name}. Computed ${n.hz.toFixed(1)} Hz, ${Math.abs(n.cents).toFixed(1)} cents ${n.cents < 0 ? 'below' : 'above'} equal temperament.`,
    invite: 'Choose a note to hear it and see its fingering.',
    label: (n, hz) => `${say(n.degree)}, ${n.name}, ${hz} hertz`,
    wave: (k, n) => `Dizi in ${k}, note ${n.degree} (${n.name}, ${n.hz.toFixed(0)} Hz). Pressure along the tube, and the tube from the front. Red holes are closed.`,
    pressure: 'Pressure', firstOpen: 'first open hole', mouth: 'mouth hole', membrane: 'membrane', fingers: 'finger holes', ends: 'end holes',
    shortened: 'D flute shortened', designed: 'designed for G', first: 'first octave', second: 'second octave', measured: 'measured', computed: 'computed'
  },
  zh: {
    key: (k, d) => `${k} 调：长 ${d.length} mm，内径 ${d.bore.toFixed(2)} mm。孔全部按住时是 ${d.notes[0].name}。`,
    still: k => `${k} 调笛子的正面`,
    note: n => `${n.degree} 是 ${n.name}。算出来是 ${n.hz.toFixed(1)} Hz，和十二平均律差 ${Math.abs(n.cents).toFixed(1)} 音分，${n.cents < 0 ? '偏低' : '偏高'}。`,
    invite: '点一个音，听声音，看指法。',
    label: (n, hz) => `${say(n.degree, '升')}，${n.name}，${hz} 赫兹`,
    wave: (k, n) => `${k} 调笛子，音 ${n.degree}（${n.name}，${n.hz.toFixed(0)} Hz）。上面是管里各处的气压，下面是笛子正面。红色的孔是按住的。`,
    pressure: '气压', firstOpen: '第一个放开的孔', mouth: '吹孔', membrane: '膜孔', fingers: '指孔', ends: '尾孔',
    shortened: 'D 调截短', designed: '为 G 调设计', first: '第一个八度', second: '第二个八度', measured: '实测', computed: '计算'
  }
};
const say = (degree, sharp = 'sharp ') => degree.replace('#', sharp);

/** Sharp and flat signs in place of # and b. */
export const pretty = s => s.replace(/#/g, '♯').replace(/([A-G])b(?=\d)/g, '$1♭');
export const text = lang => TEXT[lang.startsWith('zh') ? 'zh' : 'en'];
