"""The printed Contents, in order, and the headings each page opens with, as the scan prints them.

CONTENTS: (level, label, the words after it, printed page). Level 1 is one of the four works, 2 a point, text, preface
or chapter of a work, 3 a chapter within a point. The Contents give no page for the works: theirs is the divisional title's.

HEADS: {scan leaf: (how the first line of the text begins, [blocks])}, every heading transcribed from the scan. A
heading always stands at the top of its page. The blocks' markup is documented in scripts/layout.py.
"""

CONTENTS = [
    (1, "Six Theosophic Points", "", 1),
    (2, "Author’s Preface to the Reader", "", 3),
    (2, "The First Point.", "Of the springing of the three Principles, etc.", 5),
    (3, "Chapter I.", "Of the first growth and life from the first Principle, etc.", 5),
    (3, "Chapter II.", "Of the proprium of the principle, etc.", 23),
    (2, "The Second Point.", "Of the mixed tree of evil and good, etc.", 38),
    (3, "Chapter III.", "", 38),
    (2, "The Third Point.", "Of the origin of contrariety in growth, etc.", 45),
    (3, "Chapter IV.", "", 45),
    (2, "The Fourth Point.", "How the holy and good tree of eternal life grows through and out of all the growths "
                             "of the three principles, etc.", 55),
    (3, "Chapter V.", "", 55),
    (3, "Chapter VI.", "", 61),
    (2, "The Fifth Point.", "How a life may perish in the tree of life, etc.", 67),
    (3, "Chapter VII.", "", 67),
    (3, "Chapter VIII.", "Of the right human essence from God’s essence", 80),
    (2, "The Sixth Point.", "Of the life of darkness, wherein the devils dwell, etc.", 89),
    (3, "Chapter IX.", "", 89),
    (3, "Chapter X.", "Of the four elements of the devil and of the dark world, etc.", 102),
    (1, "Six Mystical Points", "", 113),
    (2, "Preface", "", 115),
    (2, "The First Point.", "On the blood and water of the soul", 117),
    (2, "The Second Point.", "On the election of grace, etc.", 119),
    (2, "The Third Point.", "On sin, etc.", 123),
    (2, "The Fourth Point.", "How Christ will deliver up the kingdom to his Father", 129),
    (2, "The Fifth Point.", "On Magic. What Magic is, etc.", 131),
    (2, "The Sixth Point.", "On Mystery. What it is", 136),
    (1, "On the Earthly and Heavenly Mystery", "", 139),
    (2, "The First Text", "", 141),
    (2, "The Second Text", "", 142),
    (2, "The Third Text", "", 143),
    (2, "The Fourth Text", "", 144),
    (2, "The Fifth Text", "", 147),
    (2, "The Sixth Text", "", 150),
    (2, "The Seventh Text", "", 153),
    (2, "The Eighth Text", "", 157),
    (2, "The Ninth Text", "", 161),
    (1, "On the Divine Intuition", "", 163),
    (2, "Chapter I.", "What God is, etc.", 165),
    (2, "Chapter II.", "Of the mind, will, and thoughts of human life, etc.", 179),
    (2, "Chapter III.", "Of the natural ground, etc.", 190),
    (2, "Chapter IV.", "Of the In and Out, etc.", 207),
]


def scan_leaf(printed):
    return printed + 12


HEADS = {
    13: (None, ["# Six Theosophic Points"]),
    15: ("We have written", ["## Author’s Preface to the Reader"]),
    17: ("1. We see and find", [
        "## The First Point",
        "{caps} Of the springing of the three principles. What sort of tree or life each generates in itself and from "
        "itself. How we are to investigate and know the ground of nature.",
        "### Chapter I",
        "{argument} Of the first growth and life from the first Principle. That we are so to ponder and consider it, as "
        "if it stood alone and were not mixed with the other,—what its power might be. That, therefore, we are not to "
        "think of it as being such that it is one and united in a single figure or creation; but [we are to think of it "
        "so] that we learn to explore and fathom the *centrum naturae*, and to distinguish the divine Essence from "
        "Nature."]),
    35: ("1. When life and", [
        "### Chapter II",
        "{argument} Of the proprium of the principle. What the principle is, or what they all three are."]),
    50: ("1. In God’s kingdom", [
        "## The Second Point",
        "{caps} Of the mixed tree of evil and good, or the life of the three principles in one another; how they unite "
        "and agree.",
        "### Chapter III"]),
    57: ("1. A thing that is one", [
        "## The Third Point",
        "{caps} Of the origin of contrariety in growth, in that life becomes strifeful in itself.",
        "### Chapter IV"]),
    67: ("1. A thing that dwells", [
        "## The Fourth Point",
        "{caps} How the holy and good tree of eternal life grows through and out of all the growths of the three "
        "principles, and is laid hold of by none.",
        "### Chapter V"]),
    73: ("1. If we consider", ["### Chapter VI"]),
    79: ("1. Every life is", [
        "## The Fifth Point",
        "{caps} How a life may perish in the tree of life. How it passes out of the source of love and joy into a source "
        "of misery, which is contrary to all other lives.",
        "### Chapter VII"]),
    92: ("1. The right true", ["### Chapter VIII", "{argument} Of the right human essence from God’s essence."]),
    101: ("1. The life of darkness", [
        "## The Sixth Point",
        "{caps} Of the life of darkness, wherein the devils dwell; what birth and quality it hath.",
        "### Chapter IX"]),
    114: ("1. The first element", [
        "### Chapter X",
        "{argument} Of the four elements of the devil and of the dark world; how we shall know them in this outer "
        "world."]),
    125: (None, ["# Six Mystical Points"]),
    127: ("The precious knowledge", ["## Preface"]),
    129: ("1. All that is", ["## The First Point", "{caps} On the blood and water of the soul."]),
    131: ("1. God is from", ["## The Second Point", "{caps} On the election of grace. On good and evil."]),
    135: ("1. A thing that is one", ["## The Third Point", "{caps} On sin. What is sin, and how it is sin.[^1]"]),
    141: ("1. At the creation", ["## The Fourth Point", "{caps} How Christ will deliver up the kingdom to his Father."]),
    143: ("1. Magic is the", ["## The Fifth Point", "{caps} On magic. What magic is. What the magical ground is."]),
    148: ("1. Mystery is nothing", ["## The Sixth Point", "{caps} On mystery. What it is."]),
    151: (None, ["# On the Earthly and Heavenly Mystery"]),
    153: ("The unground is", ["## The First Text"]),
    154: ("1. Seeing then there", ["## The Second Text"]),
    155: ("1. Seeing then the", ["## The Third Text"]),
    156: ("1. Seeing then the", ["## The Fourth Text"]),
    159: ("1. Seeing then there", ["## The Fifth Text"]),
    162: ("1. When we consider", ["## The Sixth Text"]),
    165: ("1. Now, seeing", ["## The Seventh Text"]),
    169: ("1. We see here", ["## The Eighth Text"]),
    173: ("1. Seeing then there", ["## The Ninth Text"]),
    175: (None, ["# On the Divine Intuition"]),
    177: ("1. Reason says", [
        "## Chapter I", "{argument} What God is; and how we shall recognize his divine nature in his manifestation."]),
    191: ("1. Reason says", [
        "## Chapter II",
        "{argument} Of the mind, will, and thoughts of human life. How it has its origin from the will of God, and how it "
        "is an object or an image of God, in which God wills, works, and dwells."]),
    202: ("John i. 1", [
        "## Chapter III",
        "{argument} Of the natural ground. How Nature is a counterstroke to the divine knowledge, whereby the eternal "
        "(one) will with the unfathomable, supernatural knowledge makes itself perceptible, visible, effectual, and "
        "desireful. And what *Mysterium magnum* is. How all is from, through, and in God. How God is so near all things, "
        "and fills all.",
        "{argument} A highly precious gate, for the reader that loveth God to well consider."]),
    219: ("1. John i. 11", [
        "## Chapter IV",
        "{argument} Of the In and Out. How the eternal will of God carries itself outwards and into perceptibility, "
        "inwards and again into the One.",
        "{argument} Here may be understood to what end the being of this world was created, and what purpose the "
        "creaturely ground serves. Further, to what end joy and sorrow have become manifest; and how God is so near all "
        "things."]),
}
