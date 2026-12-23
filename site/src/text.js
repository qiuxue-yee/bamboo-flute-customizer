// Words that change with the key or the note. The rest is in index.html and zh/index.html.
const TEXT = {
  en: {
    key: (k, d) => `Dizi in ${k}: ${d.length} mm long, bore ${d.bore.toFixed(2)} mm. With all holes closed it sounds ${d.notes[0].name}.`,
    still: k => `The dizi in ${k}, seen from the front`,
    note: n => `${n.degree} is ${n.name}. Computed ${n.hz.toFixed(1)} Hz, ${Math.abs(n.cents).toFixed(1)} cents ${n.cents < 0 ? 'below' : 'above'} equal temperament.`,
    invite: 'Choose a note to hear it and see its fingering.',
    label: (n, hz) => `${say(n.degree)}, ${n.name}, ${hz} hertz`,
    wave: (k, n) => `Dizi in ${k}, note ${n.degree} (${n.name}, ${n.hz.toFixed(0)} Hz). Computed amplitude of the acoustic pressure at resonance, relative to its maximum, and the tube from the front at the same scale. Red holes are closed.`,
    pressure: 'pressure / maximum', distance: 'distance from the mouth hole (mm)', firstOpen: 'first open hole', mouth: 'mouth hole', membrane: 'membrane', fingers: 'finger holes', ends: 'end holes',
    shortened: 'D flute shortened', designed: 'designed for G', first: 'first octave', second: 'second octave', measured: 'measured', computed: 'computed',
    degree: 'scale degree', error: 'deviation (cents)', fingered: 'nominal note of the fingering', difference: 'computed − measured (cents)', deviation: 'standard deviation (cents)',
    absolute: 'pitch', between: 'between notes', causes: { blowing: 'blowing', temperature: 'room air', printing: 'dimensions', membrane: 'membrane', 'finger and loss': 'pads, losses' },
    spread: k => `Standard deviation by cause for the ${k} flute, root mean square over the eight notes. Grey: of the pitch. Red: of the intervals, after the shift common to all notes is removed.`,
    rows: { bore: 'Bore', wall: 'Wall', plug: 'Plug', membrane: 'Membrane hole', finger: n => `Hole ${n}`, back: 'Back end holes', front: 'Front end holes', end: 'Open end' },
    drawings: { cloud: 'Clouds', plum: 'Plum blossom', bamboo: 'Bamboo', fret: 'Key fret', plain: 'Plain', own: 'Your picture' },
    flat: (l, r, own) => `The surface laid flat: ${l} mm along the flute, ${r} mm once round it. The dashed line is the front.${own ? ' Drag the picture to move it.' : ''}`,
    badPicture: 'This file could not be opened. Use a PNG, JPEG, WebP or SVG picture of up to 20 MB.', working: 'Computing …', failed: 'That did not work with this drawing. Try a simpler one.',
    saved: (n, cut) => cut ? `${n} is ready.` : `${n} is ready, but nothing is engraved: the picture is too light. Move “Darkness” to the right.`
  },
  zh: {
    key: (k, d) => `${k} 调：长 ${d.length} mm，内径 ${d.bore.toFixed(2)} mm。孔全部按住时是 ${d.notes[0].name}。`,
    still: k => `${k} 调笛子的正面`,
    note: n => `${n.degree} 是 ${n.name}。算出来是 ${n.hz.toFixed(1)} Hz，和十二平均律差 ${Math.abs(n.cents).toFixed(1)} 音分，${n.cents < 0 ? '偏低' : '偏高'}。`,
    invite: '点一个音，听声音，看指法。',
    label: (n, hz) => `${say(n.degree, '升')}，${n.name}，${hz} 赫兹`,
    wave: (k, n) => `${k} 调笛子，音 ${n.degree}（${n.name}，${n.hz.toFixed(0)} Hz）。上面是共振时管内声压的振幅，以最大值为 1；下面是同一比例的笛子正面。红色的孔是按住的。均为计算值。`,
    pressure: '声压 / 最大值', distance: '到吹孔的距离（mm）', firstOpen: '第一个放开的孔', mouth: '吹孔', membrane: '膜孔', fingers: '指孔', ends: '尾孔',
    shortened: 'D 调截短', designed: '为 G 调设计', first: '第一个八度', second: '第二个八度', measured: '实测', computed: '计算',
    degree: '音级', error: '偏差（音分）', fingered: '指法对应的音', difference: '计算 − 实测（音分）', deviation: '标准差（音分）',
    absolute: '音高', between: '音与音之间', causes: { blowing: '吹法', temperature: '室温', printing: '尺寸', membrane: '笛膜', 'finger and loss': '指垫、损耗' },
    spread: k => `${k} 调笛子各种原因造成的标准差，取八个音的均方根。灰色：音高。红色：去掉八个音共同的偏移之后，音与音之间。`,
    rows: { bore: '内径', wall: '壁厚', plug: '笛塞', membrane: '膜孔', finger: n => `第 ${n} 孔`, back: '背面尾孔', front: '正面尾孔', end: '管尾' },
    drawings: { cloud: '云纹', plum: '梅花', bamboo: '竹叶', fret: '回纹', plain: '素面', own: '自己的图片' },
    flat: (l, r, own) => `展开的表面：沿笛身 ${l} mm，绕一圈 ${r} mm。虚线是正面。${own ? '拖动图片可以移动位置。' : ''}`,
    badPicture: '打不开这个文件。请用 20 MB 以内的 PNG、JPEG、WebP 或 SVG 图片。', working: '正在计算……', failed: '这个图案刻不成，请换一个简单些的。',
    saved: (n, cut) => cut ? `${n} 已经生成。` : `${n} 已经生成，但是没有刻上图案：图片太浅。请把“深浅”往右移。`
  }
};
const say = (degree, sharp = 'sharp ') => degree.replace('#', sharp);

/** Sharp and flat signs in place of # and b. */
export const pretty = s => s.replace(/#/g, '♯').replace(/([A-G])b(?=\d)/g, '$1♭');
export const text = lang => TEXT[lang.startsWith('zh') ? 'zh' : 'en'];
