extends RefCounted

## Japanese dialogue and page cues from the approved Room 1 script (8cd9b189).
const OPENING := [
	["ん……今のは、何の音？", &"confused", &""],
	["寒っ……ここ、どこ？", &"uneasy", &""],
	["あれ……私、誰だっけ……？", &"confused", &""],
	["だめ、頭が痛い……思い出せない……", &"uneasy", &""],
]

const P12_FIRST := [
	["何か表示されてる……？", &"neutral", &"pod_p12_panel"],
	["『グラン……緊急覚醒完了』……", &"neutral", &"pod_p12_panel"],
	["……どうやら、これが私の名前みたい。", &"confused", &"pod_p12_panel"],
	["目が覚めたの、私だけ……？", &"uneasy", &""],
]

const P12_REPEAT := [
	["『グラン』……私の名前。", &"neutral", &"pod_p12_panel"],
]

const P17_FIRST := [
	["これだけ赤いランプがついてる……何て書いてあるんだろ。", &"confused", &"pod_p17_panel"],
	["だめ、エラーコードだらけだ。", &"deadpan", &"pod_p17_panel"],
	["輪郭しか見えない……", &"confused", &"pod_p17_glass"],
	["おい、大丈夫？", &"uneasy", &"pod_p17_glass"],
	["この感じだと……中の人、もう厳しそうだな……", &"uneasy", &"pod_p17_glass"],
	["一体、何が起きたんだろう……？", &"uneasy", &""],
]

const P17_REPEAT := [
	["エラーコードだらけ……", &"deadpan", &"pod_p17_panel"],
]

const P17_GLASS := [
	["輪郭しか見えない……", &"uneasy", &"pod_p17_glass"],
]

const DARK_FIRST := [
	["もう止まってるみたい。", &"neutral", &"pod_dark_panel"],
	["中の人、大丈夫かな……？", &"confused", &"pod_dark_glass"],
	["だめ、暗すぎて見えない。", &"uneasy", &"pod_dark_glass"],
	["蓋も開かなそうだし……もしかしてここ、霊安室か何か？", &"deadpan", &""],
]

const DARK_REPEAT := [
	["もう止まってる……", &"neutral", &""],
]

const DARK_GLASS := [
	["何も見えない。", &"neutral", &"pod_dark_glass"],
]

const DOOR_AFTER_DARK := [
	["……？ 自動ドア？", &"confused", &""],
	["霊安室じゃないのかな？ 死体に自動ドアはいらないよね……", &"deadpan", &""],
	["それとも、私もうゾンビになってたりする？", &"deadpan", &""],
	["……なんで、こういうのだけは覚えてるんだろ。", &"deadpan", &""],
]

const DOOR_BEFORE_DARK := [
	["……？ 勝手に開いた？", &"confused", &""],
	["もしかして、ドッキリ番組か何か？", &"confused", &""],
	["いや……記憶喪失までさせるのはやりすぎでしょ……", &"deadpan", &""],
	["……でも、なんでドッキリ番組のことは覚えてるんだろう。", &"deadpan", &""],
]

const DOOR_BLOCKED := [
	["まず、部屋の中を見ておこう……", &"neutral", &""],
]
