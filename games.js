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
  }
];
