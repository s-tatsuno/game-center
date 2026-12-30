/* ゲームを足すときは、フォルダーを作ってここに1件加える。art は画面に出す絵（SVGの中身、viewBox 0 0 200 150） */
window.GAMES = [
  {
    name: 'ワードウルフ',
    url: 'wordwolf/index.html',
    players: '3〜6人',
    time: '1回5分ほど',
    text: 'ひとりだけお題が違います。話しながらウルフを探すゲーム。通話をつないで、それぞれの端末で遊びます。',
    color: '#1d5a55',
    art: '<rect width="200" height="150" fill="#0f2b2a"/><circle cx="128" cy="58" r="38" fill="#f6e9c4"/><circle cx="114" cy="46" r="6" fill="#e6d5a6"/><path d="M0 118Q70 84 128 104T200 98V150H0Z" fill="#2b625c"/><path d="M104 112L107 88Q104 74 114 64L119 47L125 53Q134 44 146 33L143 47Q143 54 137 60Q138 72 146 83Q154 94 154 112L146 112L143 101L140 112Z" fill="#0b1c1b"/>'
  },
  {
    name: 'こころのものさし',
    url: 'monosashi/index.html',
    players: '3〜6人',
    time: '1回5〜10分',
    text: '秘密の数字を言葉でたとえて、全員で小さい順に並べる協力ゲーム。みんなの感覚のズレが見えてきます。',
    color: '#17375e',
    art: '<rect width="200" height="150" fill="#d3e8f6"/><path d="M0 96H200V132H0Z" fill="#f0bd57"/><path d="M10 96V114M30 96V107M50 96V114M70 96V107M90 96V114M110 96V107M130 96V114M150 96V107M170 96V114M190 96V107" stroke="#17375e" stroke-width="3"/><g stroke="#17375e" stroke-width="4"><rect x="22" y="38" width="42" height="50" rx="7" fill="#fff"/><rect x="79" y="26" width="42" height="62" rx="7" fill="#fff"/><rect x="136" y="14" width="42" height="74" rx="7" fill="#c93a28"/></g>'
  },
  {
    name: 'いっせーの',
    url: 'isseno/index.html',
    players: '3〜6人',
    time: '1回1分ほど',
    text: '「おにぎりの具といえば？」に全員が同時に答え、そろえば成功。相談なしで気持ちを合わせます。',
    color: '#c2185b',
    art: '<rect width="200" height="150" fill="#ffdbe4"/><g stroke="#45102d" stroke-width="4" stroke-linejoin="round"><path d="M14 18H92V62H46L32 78V62H14Z" fill="#ffd84d"/><path d="M108 30H186V74H168V90L154 74H108Z" fill="#ffd84d"/><path d="M52 88H140V130H92L78 144V130H52Z" fill="#ffd84d"/></g><g fill="#45102d"><circle cx="53" cy="40" r="9"/><circle cx="147" cy="52" r="9"/><circle cx="96" cy="109" r="9"/></g>'
  }
];
