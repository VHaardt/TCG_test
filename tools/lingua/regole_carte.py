"""Bozza inglese dei testi delle carte: frasi fisse del set, dalla più lunga alla più corta.

I testi delle carte sono quasi tutti composti dalle stesse frasi (Stanca, torna in mano, pesca...), così una
bozza automatica copre gran parte del lavoro; `tools/lingua/carte.py --bozza` la usa per le carte nuove o
cambiate e la segna "bozza": chi la rilegge toglie il segno. Una frase nuova si aggiunge qui.
Glossario dei termini: docs/lingua/glossario_en.md."""
import re

# (regex italiana, inglese): si applicano in ordine, una dopo l'altra
FRASI = [
    # parole chiave con la loro spiegazione
    (r"Scudo \*\(quando è il bersaglio, vince i pareggi\)\*", "Shield *(when it is the target, it wins ties)*"),
    (r"Assalto \*\(può attaccare nel turno in cui entra\)\*", "Assault *(it can attack the turn it enters)*"),
    (r"Rinnovo \*\(quando attacca e sconfigge un'Unità, si raddrizza\)\*", "Renewal *(when it attacks and defeats a Unit, it readies)*"),
    (r"Caccia \*\(quando attacca, puoi scegliere come bersaglio un'Unità avversaria, anche Ruotata, invece del Leader; "
     r"l'avversario può ancora opporsi con un'altra Unità, che diventa il bersaglio\)\*",
     "Hunt *(when it attacks, you may target an enemy Unit, even an Exhausted one, instead of the Leader; "
     "the opponent can still block with another Unit, which becomes the target)*"),
    (r"Bracconiere (\d+) \*\(quando attacca e il suo bersaglio è un'Unità, anche una che si oppone, \+(\d+) in questo scontro\)\*",
     r"Poacher \1 *(when it attacks and its target is a Unit, even one that blocks, +\2 in this fight)*"),
    (r"Impeto (\d+): \+(\d+) \*\(se nell'impegno hai almeno (\d+) gemm[ae], \+(\d+) in questo scontro; quando è il bersaglio contano solo le gemme di Parata\)\*",
     lambda m: f"Momentum {m[1]}: +{m[2]} *(if you have at least {m[3]} gem{'s' if m[3] != '1' else ''} in your commitment, +{m[4]} in this fight; "
               "when it is the target only Parry gems count)*"),
    (r"Furia (\d+): \+(\d+) \*\(se hai almeno (\d+) Cicatric[ei], \+(\d+) in questo scontro\)\*",
     lambda m: f"Fury {m[1]}: +{m[2]} *(if you have at least {m[3]} Scar{'s' if m[3] != '1' else ''}, +{m[4]} in this fight)*"),
    (r"Costo aggiuntivo: il tuo Leader perde (\d+) Vit[ae] \*\(rispetta il Saldo; non puoi pagarlo se ha (\d+) Vit[ae] o meno\)\* \*\*oppure\*\* Stanca \*\(ruota\)\* (\w+) tue Unità Pronte\.",
     lambda m: f"Additional cost: your Leader loses {m[1]} {'Life' if m[1] == '1' else 'Lives'} *(the Cap applies; you can't pay it if it has {m[2]} {'Life' if m[2] == '1' else 'Lives'} or fewer)* "
               f"**or** Exhaust *(rotate)* {NUMERI.get(m[3], m[3])} of your Ready Units."),
    (r"Costo aggiuntivo: il tuo Leader perde (\d+) Vit[ae] \*\(rispetta il Saldo\)\*\. Non puoi giocarla se ha (\d+) Vit[ae] o meno\.",
     lambda m: f"Additional cost: your Leader loses {m[1]} {'Life' if m[1] == '1' else 'Lives'} *(the Cap applies)*. "
               f"You can't play it if it has {m[2]} {'Life' if m[2] == '1' else 'Lives'} or fewer."),
    (r"Più copie non si sommano\.", "Multiple copies don't stack."),
    # intestazioni
    (r"\*\*Stirpe — Risonanza (\w+):\*\*", lambda m: f"**Kinship — {TIPI[m[1]]} Resonance:**"),
    (r"\*\*Risonanza (\w+):\*\*", lambda m: f"**{TIPI[m[1]]} Resonance:**"),
    (r"\*\*Stirpe:\*\*", "**Kinship:**"), (r"\*\*Fianco:\*\*", "**Flank:**"), (r"\*\*Cenere:\*\*", "**Ash:**"),
    (r"\*\*Spezza in difesa:\*\*", "**Break on defense:**"), (r"\*\*Spezza:\*\*", "**Break:**"),
    (r"\*\*Attingi\.\*\*", "**Replenish.**"), (r"\*\*Rimanda\.\*\*", "**Repel.**"), (r"\*\*Richiama\.\*\*", "**Recall.**"),
    (r"\*\*Stritola\.\*\*", "**Crush.**"), (r"\*\*Sigilla\.\*\*", "**Seal.**"), (r"\*\*Para\.\*\*", "**Parry.**"),
    (r"Scegli uno:", "Choose one:"),
    # effetti
    (r"([Uu])n'Unità avversaria Ruotata con costo ≤(\d+) torna in mano al suo proprietario", lambda m: ("A" if m[1] == "U" else "a") + f"n Exhausted enemy Unit with cost ≤{m[2]} returns to its owner's hand"),
    (r"ed è ancora in gioco, torna in mano al suo proprietario", "and is still in play, it returns to its owner's hand"),
    (r"([Qq])uando una tua Unità si oppone, ha \+(\d+) in questo scontro", lambda m: ("W" if m[1] == "Q" else "w") + f"hen one of your Units blocks, it gets +{m[2]} in this fight"),
    (r"anche l'attaccante ha −(\d+) in questo scontro", r"the attacker also gets −\1 in this fight"),
    (r"se ti attacca un'Unità con costo ≤(\d+), torna in mano al suo proprietario", r"if a Unit with cost ≤\1 attacks you, it returns to its owner's hand"),
    (r"se ti attacca un'Unità con Forza attuale pari o inferiore alle tue Cicatrici e costo ≤(\d+), sconfiggila",
     r"if a Unit with current Power equal to or less than your Scars and cost ≤\1 attacks you, defeat it"),
    (r"Forza attuale pari o inferiore alle tue Cicatrici più (\d+)", r"current Power equal to or less than your Scars plus \1"),
    (r"Forza attuale pari o inferiore alle tue Cicatrici", "current Power equal to or less than your Scars"),
    (r"Forza attuale inferiore alle tue Cicatrici", "current Power less than your Scars"),
    (r"costo pari o inferiore alle tue Cicatrici", "cost equal to or less than your Scars"),
    (r"Forza attuale ≤(\d+)", r"current Power ≤\1"),
    (r"([Mm])etti in fondo al mazzo avversario la carta in cima ai suoi Scarti",
     lambda m: ("P" if m[1] == "M" else "p") + "ut the top card of the opponent's discard pile on the bottom of their deck"),
    (r"([Rr])imetti in gioco Ruotata, dai tuoi Scarti, un'Unità con costo ≤(\d+) che non riprende carte dagli Scarti\. I suoi effetti \"quando entra\" si attivano",
     lambda m: ("R" if m[1] == "R" else "r") + f"eturn to play Exhausted, from your discard pile, a Unit with cost ≤{m[2]} that doesn't take back cards from the discard pile. Its \"when it enters\" effects trigger"),
    (r"([Rr])iprendi in mano dai tuoi Scarti (un'Unità|una Reazione|una Reliquia|una Tattica) con costo ≤(\d+)",
     lambda m: ("R" if m[1] == "R" else "r") + f"eturn {ARTICOLI[m[2]]} with cost ≤{m[3]} from your discard pile to your hand"),
    (r"([Rr])iprendi in mano dai tuoi Scarti (un'Unità|una Reazione|una Reliquia|una Tattica)",
     lambda m: ("R" if m[1] == "R" else "r") + f"eturn {ARTICOLI[m[2]]} from your discard pile to your hand"),
    (r"([Ss])configgi la Reliquia avversaria più cara con costo ≤(\d+)", lambda m: ("D" if m[1] == "S" else "d") + f"efeat the most expensive enemy Relic with cost ≤{m[2]}"),
    (r"([Ss])configgi un'Unità avversaria Ruotata", lambda m: ("D" if m[1] == "S" else "d") + "efeat an Exhausted enemy Unit"),
    (r"([Ss])configgi un'Unità avversaria", lambda m: ("D" if m[1] == "S" else "d") + "efeat an enemy Unit"),
    (r"Stanca \*\(ruota\)\* un'Unità avversaria Pronta", "Exhaust *(rotate)* a Ready enemy Unit"),
    (r"Stanca un'Unità avversaria Pronta", "Exhaust a Ready enemy Unit"),
    (r"Stanca una tua Unità Pronta", "Exhaust one of your Ready Units"),
    (r"([Rr])addrizza un'altra tua Unità Ruotata", lambda m: ("R" if m[1] == "R" else "r") + "eady another of your Exhausted Units"),
    (r"([Rr])addrizza una tua Unità Ruotata", lambda m: ("R" if m[1] == "R" else "r") + "eady one of your Exhausted Units"),
    (r"([Rr])addrizza questo (\w+)", lambda m: ("R" if m[1] == "R" else "r") + "eady this card"),
    (r"([Rr])addrizza(la|lo)", lambda m: ("R" if m[1] == "R" else "r") + "eady it"),
    (r"con Scudo e costo ≤(\d+)", r"with Shield and cost ≤\1"),
    (r"con costo ≤(\d+)", r"with cost ≤\1"), (r" e costo ≤(\d+)", r" and cost ≤\1"),
    (r"costo ≤(\d+) invece di ≤(\d+)", r"cost ≤\1 instead of ≤\2"),
    (r"se il tuo mazzo non è vuoto, pesca (\d+) in più", r"if your deck isn't empty, draw \1 more"),
    (r"il suo Bracconiere dà \+(\d+) invece di \+(\d+)", r"its Poacher gives +\1 instead of +\2"),
    (r"([Ss])e il tuo mazzo non è vuoto, pesca (\d+)", lambda m: ("I" if m[1] == "S" else "i") + f"f your deck isn't empty, draw {m[2]}"),
    (r"e il tuo mazzo non è vuoto, pesca (\d+)", r"and your deck isn't empty, draw \1"),
    (r"se il tuo mazzo non è vuoto", "if your deck isn't empty"),
    (r"([Ss])e hai almeno (\d+) Cicatric[ei]", lambda m: ("I" if m[1] == "S" else "i") + f"f you have at least {m[2]} Scar{'s' if m[2] != '1' else ''}"),
    (r"con almeno (\d+) Cicatric[ei]", lambda m: f"with at least {m[1]} Scar{'s' if m[1] != '1' else ''}"),
    (r"se nell'impegno hai almeno (\d+) gemm[ae]", lambda m: f"if you have at least {m[1]} gem{'s' if m[1] != '1' else ''} in your commitment"),
    (r"([Ss])e il tuo Leader è Risvegliato", lambda m: ("I" if m[1] == "S" else "i") + "f your Leader is Awakened"),
    (r"([Ss])e controlli un'altra (\w+)", lambda m: ("I" if m[1] == "S" else "i") + f"f you control another {m[2]}"),
    (r"([Ss])e controlli un altro (\w+)", lambda m: ("I" if m[1] == "S" else "i") + f"f you control another {m[2]}"),
    (r"se l'avversario ha almeno tante Unità quante te", "if the opponent has at least as many Units as you"),
    (r"([Ss])e la giochi da una tua Cicatrice", lambda m: ("I" if m[1] == "S" else "i") + "f you play it from one of your Scars"),
    (r"se il bersaglio è una tua Unità", "if the target is one of your Units"),
    (r"([Ss])e il bersaglio è una tua Unità", lambda m: ("I" if m[1] == "S" else "i") + "f the target is one of your Units"),
    (r"([Ss])e il bersaglio è il tuo Leader", lambda m: ("I" if m[1] == "S" else "i") + "f the target is your Leader"),
    (r"se il bersaglio era una tua Unità", "if the target was one of your Units"),
    (r"([Ss])e l'Unità giocata costa (\d+) o più", lambda m: ("I" if m[1] == "S" else "i") + f"f the Unit played costs {m[2]} or more"),
    (r"se l'attaccante è un'Unità", "if the attacker is a Unit"),
    (r"l'attaccante è un'Unità", "the attacker is a Unit"),
    (r"ed è ancora in gioco", "and is still in play"),
    (r"([Ll])'attaccante torna in mano al suo proprietario", lambda m: ("T" if m[1] == "L" else "t") + "he attacker returns to its owner's hand"),
    (r"torna in mano al suo proprietario", "returns to its owner's hand"),
    (r"([Ll])'attaccante ha −(\d+) in questo scontro", lambda m: ("T" if m[1] == "L" else "t") + f"he attacker gets −{m[2]} in this fight"),
    (r"([Ii]l bersaglio) ha \+(\d+) in questo scontro", lambda m: ("T" if m[1][0] == "I" else "t") + f"he target gets +{m[2]} in this fight"),
    (r"([Hh])a \+(\d+) Forza per ogni (Tattica|Unità) nei tuoi Scarti \(al massimo \+(\d+)\)",
     lambda m: ("G" if m[1] == "H" else "g") + f"ets +{m[2]} Power for each {TIPI[m[3]]} in your discard pile (at most +{m[4]})"),
    (r"hanno \+(\d+) Forza", r"have +\1 Power"),
    (r"([Hh])a \+(\d+) Forza", lambda m: ("H" if m[1] == "H" else "h") + f"as +{m[2]} Power"),
    (r"ha \+(\d+) in questo scontro", r"gets +\1 in this fight"), (r"hanno \+(\d+) in questo scontro", r"get +\1 in this fight"),
    (r"([−+]\d+) in questo scontro", r"\1 in this fight"),
    (r"([Ll])e tue gemme di Parata valgono \+(\d+) invece di \+(\d+)", lambda m: ("Y" if m[1] == "L" else "y") + f"our Parry gems are worth +{m[2]} instead of +{m[3]}"),
    (r"([−+]\d+) invece", r"\1 instead"),
    (r"([Dd])opo lo scontro", lambda m: ("A" if m[1] == "D" else "a") + "fter the fight"),
    (r"quando attaccano e il loro bersaglio è un'Unità", "when they attack and their target is a Unit"),
    (r"quando attaccano o si oppongono", "when they attack or block"),
    (r"quando attaccano", "when they attack"),
    (r"quando difendi senza gemme nel tuo impegno", "when you defend with no gems in your commitment"),
    (r"([Qq])uando difendi", lambda m: ("W" if m[1] == "Q" else "w") + "hen you defend"),
    (r"([Qq])uando si oppone a un'Unità con Caccia", lambda m: ("W" if m[1] == "Q" else "w") + "hen it blocks a Unit with Hunt"),
    (r"([Qq])uando una tua Unità si oppone", lambda m: ("W" if m[1] == "Q" else "w") + "hen one of your Units blocks"),
    (r"([Qq])uando si oppone", lambda m: ("W" if m[1] == "Q" else "w") + "hen it blocks"),
    (r"([Qq])uando attacca il Leader avversario", lambda m: ("W" if m[1] == "Q" else "w") + "hen it attacks the enemy Leader"),
    (r"([Qq])uando attacca e sconfigge un'Unità, si raddrizza", lambda m: ("W" if m[1] == "Q" else "w") + "hen it attacks and defeats a Unit, it readies"),
    (r"([Qq])uando attacca e sconfigge un'Unità", lambda m: ("W" if m[1] == "Q" else "w") + "hen it attacks and defeats a Unit"),
    (r"([Qq])uando una tua Unità che attacca sconfigge un'Unità", lambda m: ("W" if m[1] == "Q" else "w") + "hen one of your attacking Units defeats a Unit"),
    (r"([Qq])uando una tua Unità sconfigge un'Unità in uno scontro", lambda m: ("W" if m[1] == "Q" else "w") + "hen one of your Units defeats a Unit in a fight"),
    (r"\(anche se è sconfitta anch'essa\)", "(even if it is defeated too)"),
    (r"([Qq])uando sconfigge un attaccante", lambda m: ("W" if m[1] == "Q" else "w") + "hen it defeats an attacker"),
    (r"([Qq])uando il tuo Leader attacca", lambda m: ("W" if m[1] == "Q" else "w") + "hen your Leader attacks"),
    (r"([Qq])uando il tuo Leader Rimargina", lambda m: ("W" if m[1] == "Q" else "w") + "hen your Leader Heals"),
    (r"([Qq])uando giochi una Reazione da una tua Cicatrice", lambda m: ("W" if m[1] == "Q" else "w") + "hen you play a Reaction from one of your Scars"),
    (r"([Qq])uando attacca", lambda m: ("W" if m[1] == "Q" else "w") + "hen it attacks"),
    (r"([Qq])uando entra", lambda m: ("W" if m[1] == "Q" else "w") + "hen it enters"),
    (r"([Ll])e tue Unità con (\w+) che cacciano un'Unità Ruotata", lambda m: ("Y" if m[1] == "L" else "y") + f"our Units with {PAROLE.get(m[2], m[2])} that hunt an Exhausted Unit"),
    (r"([Ll])e tue Unità con (\w+)", lambda m: ("Y" if m[1] == "L" else "y") + f"our Units with {PAROLE.get(m[2], m[2])}"),
    (r"([Ll])e tue Unità che attaccano il Leader avversario", lambda m: ("Y" if m[1] == "L" else "y") + "our Units attacking the enemy Leader"),
    (r"([Ll])e tue Unità", lambda m: ("Y" if m[1] == "L" else "y") + "our Units"),
    (r"([Oo])gni tuo personaggio che attacca", lambda m: ("E" if m[1] == "O" else "e") + "ach of your attacking characters"),
    (r"([Ll])e tue carte con Furia contano (\d+) Cicatrice in più", lambda m: ("Y" if m[1] == "L" else "y") + f"our cards with Fury count {m[2]} extra Scar"),
    (r"Rimarginare non costa gemme", "Healing costs no gems"),
    (r"se hai almeno (\d+) gemm[ae] di Parata", lambda m: f"if you have at least {m[1]} Parry gem{'s' if m[1] != '1' else ''}"),
    (r"e almeno (\d+) gemm[ae] di Parata", lambda m: f"and at least {m[1]} Parry gem{'s' if m[1] != '1' else ''}"),
    (r"\+(\d+) Forza", r"+\1 Power"),
    (r"⟳, (\d+) Brace:", lambda m: f"⟳, {m[1]} Ember{'s' if m[1] != '1' else ''}:"),
    (r"⟳, il tuo Leader perde (\d+) Vita \*\(rispetta il Saldo\)\* oppure", r"⟳, your Leader loses \1 Life *(the Cap applies)* or"),
    (r"Non puoi pagare in Vita se il tuo Leader ha (\d+) Vite o meno", r"You can't pay with Life if your Leader has \1 Lives or fewer"),
    (r"Il tuo massimo di Guardia aumenta di (\d+) \(in totale mai più di (\d+), anche Alle Corde\)", r"Your maximum Guard increases by \1 (never more than \2 in total, even On the Ropes)"),
    (r"([Gg])iocala solo se", lambda m: ("P" if m[1] == "G" else "p") + "lay it only if"),
    (r"([Ss])ubito,", lambda m: ("I" if m[1] == "S" else "i") + "mmediately,"),
    (r"([Pp])esca (\d+) in più", lambda m: ("D" if m[1] == "P" else "d") + f"raw {m[2]} more"),
    (r"pesca (\d+) invece", r"draw \1 instead"),
    (r"([Pp])esca (\d+)", lambda m: ("D" if m[1] == "P" else "d") + f"raw {m[2]}"),
    (r"(?<=hand) e (una Reazione|una Reliquia|un'Unità) con costo ≤(\d+)", lambda m: f" and {ARTICOLI[m[1]]} with cost ≤{m[2]}"),
    (r"riprendi anche (una Reliquia|un'Unità) con costo ≤(\d+)", lambda m: f"also return {ARTICOLI[m[1]]} with cost ≤{m[2]}"),
    (r"([Pp])oi,", lambda m: ("T" if m[1] == "P" else "t") + "hen,"), (r", poi, ", ", then, "),
    (r"si raddrizza", "it readies"),
    (r"\(anche questo (\w+)\)", "(this one too)"),
    (r"\(se è la preda della Caccia, l'attacco prosegue sul Leader\)", "(if it is the Hunt's prey, the attack continues to the Leader)"),
    (r"sconfiggila", "defeat it"),
    (r"\bin questo turno è già entrato un altro tuo (\w+)", lambda m: f"another of your {m[1]}s has already entered this turn"),
    (r"\bse\b", "if"), (r"\be\b", "and"), (r"\binvece\b", "instead"), (r"\boppure\b", "or"),
    (r"\(≤(\d+) se la giochi da una tua Cicatrice\)", r"(≤\1 if you play it from one of your Scars)"),
    (r"\(≤(\d+) se hai almeno (\d+) Cicatric[ei]\)", lambda m: f"(≤{m[1]} if you have at least {m[2]} Scar{'s' if m[2] != '1' else ''})"),
    (r"nel tuo turno", "on your turn"),
    (r"\bcon (current|Scudo|Furia|cost)", lambda m: "with " + {"Scudo": "Shield", "Furia": "Fury"}.get(m[1], m[1])),
    (r"\bdue\b", "two"), (r"\btre\b", "three"),
]
TIPI = {"Tattica": "Tactic", "Unità": "Unit", "Reazione": "Reaction", "Reliquia": "Relic"}
ARTICOLI = {"un'Unità": "a Unit", "una Reazione": "a Reaction", "una Reliquia": "a Relic", "una Tattica": "a Tactic"}
PAROLE = {"Assalto": "Assault", "Caccia": "Hunt", "Furia": "Fury", "Scudo": "Shield", "Impeto": "Momentum"}
NUMERI = {"due": "two", "tre": "three", "quattro": "four"}
RAZZE = {"Elfa": "Elf", "Nano": "Dwarf", "Goblin": "Goblin"}


def bozza(testo):
    """Il testo inglese di una carta, frase per frase: va sempre riletto."""
    t = testo
    for rx, via in FRASI:
        t = re.sub(rx, via, t)
    for a, b in RAZZE.items():
        t = re.sub(rf"\banother {a}\b", f"another {b}", t)
    return t


ITALIANO = re.compile(r"\b(il|la|le|lo|gli|un|una|di|del|della|dai|nel|con|che|quando|tuo|tua|tuoi|sua|suo|ha|hai|è|più|questo|questa|scontro|pesca|carta|mazzo|Scarti|Unità|Brace|gemm[ae]|Cicatric[ei]|Vit[ae])\b")


def resta_italiano(t):
    """Le parole italiane rimaste in una bozza (vuoto = la bozza sembra tutta inglese)."""
    return sorted(set(ITALIANO.findall(re.sub(r"\*\*[^*]+\*\*", "", t))))
