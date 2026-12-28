---
versione: 4.0
basato_su: v1.4
preset: V14
tradotto_da: 7216bb8cd14b da707dfe6451
---

## The game in a minute {#la-partita-in-un-minuto}

Two players, one **Leader** each and a deck of {{mazzo}} cards. The Leader always stays in play: it's the one you have to bring down. Every time you hit it, one of its Lives turns face up and becomes a **Scar**. Scars don't go away: they stay on the table and the wounded player can use them to defend or take them back into hand.

<div class="griglia" markdown="1">
<div markdown="1">
#### How you win
Take away all the opponent's Lives (usually {{life}}; the number is printed on their Leader): their Leader is **On the Ropes**. Then hit it again when it has no fresh wounds (taken this turn): that's the **final blow**.
</div>
<div markdown="1">
#### The resource
**Gems** :gemma:, all identical. Each turn you take from the supply as many as the round says (up to {{brace_max}}). You spend them to play cards or put them into an attack.
</div>
<div markdown="1">
#### Defense
The gems you don't use go onto your Leader at the end of your turn as **Guard**: on the opponent's turn you use them to parry blows (+{{parata_per_gemma}} each).
</div>
<div markdown="1">
#### Acting has a cost
Whoever attacks or uses a :ruota: ability **rotates** and stays rotated until your next turn. A rotated character can't defend you.
</div>
<div markdown="1">
#### Cards help each other
Some **resonate** when you play others, some count on their **Kinship**, some **Flank** the fighters, some are at their best when you **Stoke** them.
</div>
</div>

::: ricorda The rhythm
Turns are **closed**: only the active player plays. The opponent steps in at three fixed moments of each attack: they can call a **Flank**, they can **block** with one of their Units and they can **answer** with Guard and one card (a Reaction, or a Relic to break). There is no stack of effects to resolve backwards.
:::

## What you need {#cosa-serve}

- **1 Leader** each, outside the deck. It's a two-sided card: **Base** side and **Awakened** side.
- **1 deck of {{mazzo}} cards** each.
- Identical **gems** in a **common supply** in the middle of the table: about {{gemme_scorta}} per player, so about {{gemme_totali}} in all.
- **1 round track card** with **1 marker**, shared.

No dice, counters or other tokens. Every state is shown by **rotating cards**.

[[figura:carta_leader|The Leader on both sides. The Awakened side is used when the Leader drops to {{awaken_at_life}} Lives or fewer.]]

### How to read a card

The card's color says which Leaders can use it: Red, Blue, Black, Green; Neutral cards go in any deck. Every card also has a **rarity**: Common, Rare, Epic or Legendary.

[[figura:anatomia_carta|A Unit from the set. The cost is paid in gems; Power is used to attack and to defend.]]

Colored Units also have a **race**, written next to the type: Dwarves and Demons (Red), Tritons and Sirens (Blue), Pirates (Blue and Red), Undead and Treants (Black), Elves and Goblins (Green). It matters for **Kinship**, whatever the color.

There are four card types in the deck:

| Type | When you play it | What it does |
|---|---|---|
| **Unit** | On your turn, paying its cost | Stays on the field, attacks and defends. It enters upright but **Fresh**: it attacks and blocks from your next turn. At most {{max_units}} |
| **Tactic** | On your turn, outside an attack | Takes effect immediately, then goes to the discard pile |
| **Relic** | On your turn, paying its cost | Stays on the field with a permanent effect. Some can be **broken** for a one-time effect. It has no Power and can't be attacked. At most {{max_relics}} |
| **Reaction** | Only on the opponent's turn, when you defend | Modifies the attack in progress, then goes to the discard pile. On your turn you can only **Stoke** it |

Units and Leaders together are called **characters**.

### The round track

A **round** is one turn of P1 followed by one turn of P2. The track tells both players how many gems to take and when the game speeds up.

[[figura:tracciato|The thresholds printed on the track apply to both players.]]

## The table {#il-tavolo}

[[figura:tavolo|One player's table. The opponent has the same layout, mirrored, on the other side.]]

| Zone | Who sees it | What it holds |
|---|---|---|
| **Deck** | Nobody | You draw from the top |
| **Hand** | Only you | At most {{hand_limit}} cards at the end of your turn |
| **Life** | **Nobody, not even you** | as many face-down cards under the Leader as the starting Life printed on it ({{life}}); you always take the top one |
| **Scars** | Everyone | Lost Lives, face up |
| **Field** | Everyone | The Leader, up to {{max_units}} Units and up to {{max_relics}} Relics |
| **Discard pile** | Everyone | Defeated Units, used Tactics and Reactions, broken Relics, Stoked cards. **In order**: the latest arrival is on top |

Gems are always visible. They can be in four places: in the common **supply**, in your **Embers** (in front of you, on your turn), in your **Guard** (on top of the Leader, on the opponent's turn) or in the **commitment** (in the middle, during an attack). **Spending** a gem means putting it back in the supply. Gems never go on Units.

::: attenzione Full field
With {{max_relics}} Relics you can't play a third. With {{max_units}} Units you can play another one only by **Dismissing**: choose one of your Units and put it in the discard pile to make room. You must pay the whole cost in gems, without Stoking. The dismissed Unit is not "defeated".
:::

## Setup {#preparazione}

1. Choose **at random** who starts: that's **P1**. The other is **P2**.
2. Put the Leader on the field, **Base** side up, upright.
3. Shuffle your deck and draw **{{hand}} cards**.
4. **Mulligan**, only once, first P1 then P2: you may put from 0 to {{mulligan_max}} cards from your hand on the bottom of your deck, in any order, and draw as many. The deck is not reshuffled.
5. Put the top **{{life}} cards** of your deck (starting Life is printed on the Leader) face down under the Leader, without looking: these are your **Lives**.
6. The round marker goes before box 1. All gems are in the supply.
7. P1 begins.

::: ricorda The first player's advantage
Going first is an advantage, so: **nobody attacks in round {{no_attack_round}}**, **P1 doesn't draw in round 1** and **P2 takes 1 extra gem in rounds {{round_g2}}** (it's printed on the track).
:::

## The turn {#il-turno}

Each turn has four phases, always in this order. The **active player** is the one whose turn it is; the other is the **defender**.

[[figura:turno|The four phases of the turn, with their steps in order.]]

### 1. Refresh

1. If you're P1, **advance the round marker** by one box.
2. **Twilight**: from round {{crepuscolo_round}}, only on P1's turn (see [The end of the game](#la-fine-della-partita)).
3. Put the **Guard** gems left on your Leader back in the supply.
4. **Ready** your Leader and your Units.
5. Take your **Embers** from the supply: as many gems as the round number, up to a maximum of {{brace_max}}. If you're P2, in rounds {{round_g2}} take one more.

### 2. Draw

Draw 1 card. P1 doesn't draw in round 1. If you have to draw and your deck is empty, you lose 1 Life instead (see [Special cases](#casi-particolari)).

### 3. Main phase

Take as many actions as you like, one at a time and in any order. Each action resolves completely before the next.

| Action | Cost | Notes |
|---|---|---|
| Play a Unit | Ember gems | It enters upright but **Fresh**: it doesn't attack this turn (unless Assault) and doesn't block until your next turn. It can already Flank and use :ruota: |
| Play a Relic | Ember gems | At most {{max_relics}} |
| Play a Tactic | Ember gems | It resolves and goes to the discard pile |
| **Stoke** | another card from your hand | Once per turn. It pays 1 gem of the card you're playing, or you throw away a Reaction just for its Ash (see [Combos](#le-combo)) |
| Use a :ruota: ability | rotate the card, plus whatever is printed | Only if the card is upright |
| **Heal** | 1 Ember gem | Take one of your upright Scars back into hand. Once per turn |
| **Break** a Relic | nothing | Only if the card says **Break**: it goes to the discard pile and gives its effect |
| **Attack** | rotate the attacker | With one of your upright characters, not a Unit that entered this turn (unless Assault). Never in round {{no_attack_round}} |

After an attack you go back to the main phase: you can play more cards and attack again with another upright character.

::: attenzione Costs are paid in full
An action you can't pay for completely can't be taken. This applies to Life costs too.
:::

### 4. End

1. "At end of turn" effects resolve.
2. **Form your Guard**: move the Ember gems you didn't use onto your Leader, up to your **maximum Guard** ({{guard_max}} on the Base side). The others go back to the supply.
3. **All fresh Scars** of both players are turned upright.
4. If you have more than {{hand_limit}} cards in hand, discard down to {{hand_limit}}.

Then it's the opponent's turn.

## Combos {#le-combo}

Almost every card does something more together with another one. There are five ways to combine them, and in one turn you can use several.

### Resonance

A Unit or Relic on the field with "**Type Resonance**" makes its effect when you play **another** card of that type (Unit, Tactic, Relic or Reaction).

- It triggers **once per turn** per card, after the card played has resolved. It also works on the opponent's turn: a Reaction you play to defend yourself lights up your Reaction Resonances after the fight.
- If it has no target, or its condition isn't met, it doesn't trigger and isn't used up: it can trigger later.
- If more than one triggers, Units first, from the oldest on the field, then Relics.
- Stoking, breaking, dismissing and returning to play from the discard pile are **not** playing a card.

### Stoke and Ash

Once per turn you may put a card from your hand into the discard pile:

- **while playing another one** (Unit, Tactic or Relic) that costs at least 1: the Stoked card, of any type, pays **1 gem**;
- **on its own**, if it's a **Reaction**: it pays nothing and you play nothing else.

If the Stoked card has an "**Ash**" line, that effect resolves immediately, before the card you're playing. If you play the card normally, its Ash doesn't count.

P1 doesn't Stoke in round 1. A Stoked card can't return to hand or to play in the same turn.

### Kinship

The effect of a Unit with "**Kinship**" works only if you control **another Unit of the same race**. One is enough.

### Rally

Race also matters for cost: **once per turn**, a Unit costs **1 gem less** if you already control a Unit of **its same race**. Two Dwarves in a row, two Sirens in a row: the second one arrives sooner.

### Accord

Some "Choose one" cards have an **Accord** line: if you control a Unit of the named race, instead of choosing you do **both**. Deploy the right Unit first, and the Tactic pays off twice.

### Flank

At the start of each attack you can rotate another upright Unit of yours with a "**Flank**" line, to help the fighter: see [The attack](#lattacco).

### Echo

A card with "**Echo**" can also be played **from your discard pile**, paying its cost **plus 1 gem**. Only one Echo per turn, all in gems: you can't Stoke here. A Tactic played this way then goes to the bottom of your deck; a Unit enters play as usual.

### Relics that break

A Relic with "**Break**" can be thrown away for an effect, and some cards take it back from the discard pile.

::: esempio One hand, many turns
You have a Unit on the field with "**Tactic Resonance:** draw 1". You play a 2-cost Tactic and Stoke another one with "**Ash:** draw 1": you spend 1 gem, draw for the Ash, the Tactic does its thing and the Unit resonates, so you draw again. Or you keep the second Tactic for the next turn, and this time you pay 2.
:::

## Gems {#le-gemme}

Gems are a single resource with two uses: on your turn they're **Embers** (attack and cards), on the opponent's turn they're **Guard** (defense). What you spend to attack doesn't protect you afterwards.

[[figura:gemme|The cycle of the gems. Every gem always ends up in the common supply.]]

- **Spend**: you pay for cards and abilities with Embers. Abilities and cards are **always paid with Embers**, never with Guard.
- **Commit to an attack**: each Ember gem you put into one of your attacks gives **+{{forza_per_gemma}}** to the attacker's Power. After the attack it goes back to the supply.
- **Guard**: in your End you move your leftover Embers onto the Leader, up to your maximum Guard. On the opponent's turn each Guard gem you commit gives **+{{parata_per_gemma}}** to defense (that's **Parry**) or pays the cost of a Reaction.

### Maximum Guard

| Leader | Maximum Guard |
|---|---|
| Base side | {{guard_max}} |
| Awakened side | {{guard_max_awakened}} |
| On the Ropes | +{{guard_alle_corde_bonus}} (so {{guard_max_corde}} on Base, {{guard_max_risv_corde}} on Awakened) |
| Cards that raise it | as much as printed on the card |

If the maximum goes down (for example a card that raised it leaves play), the excess gems go back to the supply right away. If it goes up during the opponent's turn (for example because the Leader Awakens), only the cap rises: you don't get new gems.

::: esempio Embers and Guard in one turn
Round 4: P1 takes 4 gems. They spend 2 on a Unit and commit 1 to an attack. 1 is left: in the End they put it on the Leader as Guard. On P2's turn they can use it to parry (+{{parata_per_gemma}}) or to pay for a 1-cost Reaction.
:::

## Upright and rotated {#dritto-e-ruotato}

Every card on the field is **upright** (ready) or **rotated** 90°. Rotated only means **"it has already acted"**.

[[figura:pronto_ruotato|A card's state can be seen at a glance.]]

- A card rotates when it **attacks**, when it **blocks**, when it **Flanks**, when it uses a :ruota: ability or when an effect **Exhausts** it.
- A rotated character can't attack, block, Flank or use :ruota: abilities.
- Units you play **enter upright**, but they're **Fresh**: they don't attack the turn they enter (with **Assault** they do) and don't block until your next turn. Meanwhile they can Flank and use their :ruota: abilities.
- Your characters ready in your Refresh. A card can ready a Unit earlier too, but **only on your turn** and **at most once per turn** for each Unit.
- Being rotated does **not** make a card attackable. You always attack the Leader (except with the Hunt keyword).

::: ricorda Acting costs you defense
If you attack with a Unit, it stays rotated for the whole of the opponent's turn and won't be able to block their attacks. A Unit you've just played can't block on the opponent's turn either, because it's Fresh: it can still Flank for the defender, though. Every turn, choose who strikes and who stays on guard.
:::

## The attack {#lattacco}

An attack is a main-phase action and resolves in **six steps**. The target is **always the enemy Leader**, unless the defender blocks with a Unit.

[[figura:scontro|The six steps of an attack: in orange the attacker decides, in blue the defender.]]

### The steps

1. **Declaration.** Choose one of your upright characters and **rotate it**. "When it attacks" effects resolve.
    Then comes the **Flank**: first the attacker, then the defender, each may rotate **another** upright Unit of theirs with a "**Flank**" line (even a Fresh one). The fighter on that side gets the +1 Power, if written; the rest of the line resolves immediately. A Unit that Flanked can no longer block.
2. **Block (defender).** The defender may rotate **one** of their upright, non-Fresh Units: it becomes the target instead of the Leader. The Leader can't block.
3. **Attacker's commitment.** Put from 0 to all of your Ember gems in the middle, **face up**. Each is worth +{{forza_per_gemma}}.
4. **Defender's answer.** After seeing your gems, the defender puts from 0 to all of their Guard gems in the middle and may use **at most one card**: a Reaction, from hand or from one of their upright Scars, or one of their Relics with **Break on defense**. Their gems pay the Reaction's cost first (it's played only if they pay it and if the condition it prints is met, when it has one); each remaining gem is worth +{{parata_per_gemma}} (**Parry**).
5. **Comparison.** The attacker's Power is compared with the target's defense value.
6. **Outcomes.** Defeated Units go to the discard pile, a Leader that was hit loses a Life, all committed gems go back to the supply and "when it defeats" and "after the fight" effects resolve.

### The count

<div class="griglia" markdown="1">
<div markdown="1">
#### <span class="att">Attack</span>
- Attacker's Power
- \+ {{forza_per_gemma}} for each committed gem
- \+ Flank and card bonuses
</div>
<div markdown="1">
#### <span class="dif">Defense</span>
- The Leader's **Toughness** ({{tempra}}; {{tempra_tarda}} from round {{tempra_tardo}}) or the target Unit's Power
- \+ {{parata_per_gemma}} for each Parry gem
- \+ Flank, Reaction and card bonuses
</div>
</div>

| Attacker | Defender | Result |
|---|---|---|
| Unit or Leader | **Leader** | If the attack is **equal to or greater than** the defense, it **hits**: the Leader loses 1 Life. Otherwise nothing happens. The attacker is never defeated |
| Unit | **Unit** | The Unit with the lower value is defeated. On a tie **both** are defeated |
| Leader | **Unit** | If the attack is equal or greater, the Unit is defeated. Otherwise nothing happens. The Leader is never defeated |

**Shield**: a Unit with Shield wins ties when it's the target. Against a Unit on a tie only the attacker is defeated; against a Leader the Unit with Shield is defeated only if the attack is **greater**.

::: esempio An attack on the Leader
Round 5. P1 attacks with a Power 3 Unit and the defender doesn't block: the target is P2's Leader, Toughness {{tempra}}. P1 commits 2 gems: attack 3 + 2 = **5**.

P2 has 2 Guard gems. If they commit 1, defense is {{tempra}} + {{parata_per_gemma}} = **6**: the attack is stopped. If they commit nothing, 5 vs {{tempra}}: the attack hits and P2 loses a Life.
:::

::: esempio A Reaction
P1 attacks the Leader with attack **6**. P2 commits 2 Guard gems and plays a 1-cost Reaction ("The attacker gets −2 in this fight"): the first gem pays for the Reaction, the second is Parry. Attack 6 − 2 = **4**, defense {{tempra}} + {{parata_per_gemma}} = **6**. Stopped.
:::

::: esempio A Scar pays
Same attack of 6, but P2 has only one Guard gem and one upright Scar. They put the Scar in the discard pile: it pays for the Reaction, and the gem becomes Parry. Defense is the same as before.
:::

::: esempio Blocking with a Unit
P1 attacks with a Power 4 Unit. P2 blocks with a Power 2 Unit and rotates it. P1 commits 1 gem: 5. P2 commits 1 Parry gem: 2 + {{parata_per_gemma}} = 4. The lower value loses: P2's Unit is defeated, and P2's Leader hasn't lost any Lives.
:::

::: esempio A Flank that opens the way
P1 attacks with a Power 3 Unit and Flanks with another: "**Flank:** on your turn, Exhaust a Ready enemy Unit with cost ≤2". P2's only upright Unit rotates and can no longer block: the blow goes to the Leader.
:::

If a Flank takes the attacker out, the attack fades before any gems are spent. If it takes out the hunted Unit, the attack continues to the Leader.

### Who decides what

- **Attacker**: who attacks and who Flanks for them (step 1), how many gems to commit (step 3).
- **Defender**: who Flanks on their side (step 1); whether and with which Unit to block (step 2); how many Guard gems to commit and whether to play a Reaction (step 4).

Gems are always face up and choices are made in sequence: the attacker never answers the defender's answer.

::: ricorda No bonus lasts beyond the attack
All "in this fight" bonuses end when the attack is resolved. There are no "until end of turn" bonuses.
:::

## Lives and Scars {#vite-e-cicatrici}

When your Leader loses a Life, the top card of the Life pile turns **face up** and goes among your **Scars**, **fresh** (that is, rotated).

[[figura:cicatrici|The path of a lost Life.]]

### Fresh and upright Scars

- A **fresh** Scar was born this turn. It's kept rotated and is turned upright in the turn's **End**.
- An **upright** Scar can be used: you can play it as a **Reaction** (if it's a Reaction card), use it to **pay** 1 gem of a Reaction or take it back into hand with **Heal**.
- Fresh Scars can't be used, but they protect: as long as the Leader has at least one, the opponent can't deal it the final blow.

### The Cap: how many wounds per turn

A Leader can have at most **{{saldo}} fresh Scars** (from round {{saldo_late_round}}: **{{saldo_late}}**). That's the **Cap**. If it already has them, any other Life loss that turn **is ignored**. You don't need a counter: just count the rotated Scars.

::: esempio The Cap
Round 6. P1 hits P2's Leader three times. The first and second blows create two fresh Scars. The third hits, but P2 already has {{saldo}} fresh ones: the loss is ignored. In P1's End the two Scars are turned upright.
:::

### Heal

> Once per turn, 1 Ember gem: take one of your **upright** Scars back into hand.

Every Leader can do it and it doesn't rotate: it can still attack afterwards. Healing doesn't give you the Life back: you recover the card. You can do it even with {{hand_limit}} or more cards in hand (the excess is discarded in the End).

### The Scar that parries

> Once per attack, when you play a Reaction you may put one of your **upright** Scars in the discard pile: it pays 1 gem of the cost.

This applies only to Reactions, not to breaking nor to paying for other cards. So you have three ways to use a wound: take it back into hand, play it if it's a Reaction, spend it to defend yourself. Whoever keeps their Scars, though, makes the cards that count them stronger.

### Awakening

When your Leader drops to **{{awaken_at_life}} Lives or fewer** (with {{life}} starting Lives that means having lost at least {{vite_risveglio}}), it turns to its **Awakened** side: Power {{leader_power_awakened}}, Toughness {{tempra_risv}} ({{tempra_tarda}} from round {{tempra_tardo}}), maximum Guard {{guard_max_awakened}} and its Awakened-side ability. It happens only once, it's permanent and it can happen on the opponent's turn too. If it was rotated it stays rotated.

## How you win {#come-si-vince_1}

### On the Ropes

A Leader is **On the Ropes** when it has **0 Lives**. From round {{corde_one_life_round}} it is also with **1 Life**. You don't need to mark it: you can tell from the Life and the track.

### The final blow

**You win** when one of your attacks hits the enemy Leader while it's **On the Ropes and has no fresh Scars**.

Since fresh Scars are turned upright only at the end of the turn, whoever goes On the Ropes always has **a whole turn** to react before the final blow.

::: esempio The final blow
Round 7. P2's Leader has 1 Life. P1 hits it: the Life becomes a fresh Scar and the Leader is at 0, **On the Ropes**. A second blow in the same turn doesn't win, because there's a fresh Scar.

In P1's End the Scar is turned upright. P2 plays their turn and in their End can put 1 extra Guard gem on the Leader, because it's On the Ropes.

Round 8: P1's first attack that hits is the **final blow**.
:::

### All the ways to win

1. The **final blow**.
2. The opponent has to draw from an empty deck when they already have 0 Lives.
3. **Twilight** (from round {{crepuscolo_round}}): if the enemy Leader is On the Ropes at the Twilight check, they lose.

There are no draws and no wins on points. If two conditions happen at the same moment, **the active player loses**.

## The end of the game {#la-fine-della-partita}

The track guarantees that the game ends. The further you go, the riskier it gets:

| From round | What changes |
|---|---|
| {{saldo_late_round}} | The Cap rises to {{saldo_late}} fresh Scars |
| {{tempra_tardo}} | Both Leaders' Toughness drops to {{tempra_tarda}} |
| {{corde_one_life_round}} | A Leader with 1 Life is already On the Ropes |
| {{crepuscolo_round}} | **Twilight** at every P1 Refresh |

### Twilight

From round {{crepuscolo_round}}, at the start of each P1 turn (step 2 of the Refresh), **both Leaders are checked together**:

- if **only one** Leader is On the Ropes, its player **loses**;
- if **both** are, whoever has fewer Lives loses; with equal Lives P1 loses;
- if **neither** is On the Ropes, each loses **{{crepuscolo_loss}} Lives**. These Scars come in already **upright** and don't count for the Cap.

On P2's turn Twilight does nothing.

::: esempio A guaranteed end
At the latest, a player loses in P1's Refresh of these rounds, depending on the Lives they have at the start of round {{crepuscolo_round}}:

| Loses at the latest in | Lives at the start of round {{crepuscolo_round}} |
|---|---|
{{fine_garantita_righe}}
:::

## The Leader {#il-leader}

| | Power | Toughness | Starting Lives | Maximum Guard |
|---|---|---|---|---|
| Base side | {{leader_power}} | {{tempra}} ({{tempra_tarda}} from round {{tempra_tardo}}) | {{life}} | {{guard_max}} |
| Awakened side | {{leader_power_awakened}} | {{tempra_risv}} ({{tempra_tarda}} from round {{tempra_tardo}}) | — | {{guard_max_awakened}} |

- The Leader is always in play: it can't be defeated, removed or Exhausted. It can't block.
- It **attacks** like a Unit, with its Power. Attacking rotates it, so it attacks at most once per turn.
- Against a Leader that doesn't defend (Toughness {{tempra}}, no Parry), the Base Leader must commit at least {{gemme_leader_base}} gem to hit; the Awakened Leader hits even without gems. From round {{tempra_tardo}}, with Toughness {{tempra_tarda}}, the Base Leader does too.
- Every Leader has **Heal** and one ability of its own per side. The Leader's defense abilities are **always active**: they don't rotate it and cost no gems.
- "**When your Leader attacks**" abilities resolve right after the declaration, **before** the defender chooses whether to block.

## The discard pile is a resource {#gli-scarti-sono-una-risorsa}

The discard pile is face up and **in order**: every new card goes **on top**. It matters for three things.

- **Taking back**: several cards return cards from your discard pile to your hand, or put them back into play. If more than one card qualifies, you choose. A card that takes back from the discard pile can't take back another one that does the same.
- **Sealing**: some cards take the top card of the opponent's discard pile and put it on the bottom of their deck, before they can take it back.
- **Counting**: some Units get +1 Power for each card of a type in your discard pile, up to the maximum written. If those cards leave the discard pile, the Power goes down right away.

So throwing a card away isn't always losing it: you can Stoke a cheap Unit and take it back on a later turn.

## Building your deck {#costruire-il-mazzo}

- Exactly **{{mazzo}} cards**.
- At most **{{copie}} copies per {{copie_per}}**. Cards with the same printed name (the **twins**: same type, cost, Power and text) count together. A card without a name of its own is counted by ID; two cards with the same text but a different cost have different names.
- A **Legendary** card (only the boss Units) goes in at most **{{copie_leggendarie}} copy**.
- Each card must have **all its colors among the Leader's**, or be **Neutral**. For a single-color card that color is enough; a Black/Green card wants a Black/Green Leader.
- **Rarity** (Common, Rare, Epic, Legendary) says how complex or unique a card is, not how strong. Beyond the Legendary limit it changes nothing in play.
- Leaders have 1 or 2 colors. There are no resource cards in the deck: the resource is gems.

| Color | Play style | Typical keywords |
|---|---|---|
| <span class="colore rosso"></span>**Red** | Pressure: all gems into Power, Units that ready | Assault, Momentum, Renewal |
| <span class="colore blu"></span>**Blue** | Defense, Guard, counterattack | Shield, Reactions |
| <span class="colore nero"></span>**Black** | Wounds become power | Fury, Scars, Life costs |
| <span class="colore verde"></span>**Green** | Hunting Units | Poacher, Exhaust, Hunt, :ruota: |
| <span class="colore neutro"></span>**Neutral** | The glue between colors | any |

## Keywords {#parole-chiave}

<dl class="chiavi" markdown="1">
<dt>Assault</dt>
<dd>The Unit can attack the turn you play it (never in round {{no_attack_round}}). Like the others, it can't block until your next turn.</dd>
<dt>Fresh</dt>
<dd>A Unit that just entered: it doesn't attack this turn and doesn't block until your next turn. It can Flank. A fresh <strong>Scar</strong>, instead, is a Life lost this turn.</dd>
<dt>Ready</dt>
<dd>Upright: it can still attack, block, Flank and use abilities. The opposite is <strong>Exhausted</strong>.</dd>
<dt>Shield</dt>
<dd>When it's the target, it wins ties: against a Unit on a tie only the attacker is defeated; against a Leader it's defeated only if the attack is greater. It rotates when it blocks, like the others.</dd>
<dt>Type Resonance</dt>
<dd>Once per turn, when you play <strong>another</strong> card of that type (Unit, Tactic, Reaction or Relic), this card on the field makes its effect. If it can't, it isn't used up.</dd>
<dt>Stoke</dt>
<dd>Once per turn put a card from your hand in the discard pile: it pays 1 gem of another card you're playing. You can also Stoke a Reaction on its own, just for its Ash.</dd>
<dt>Ash</dt>
<dd>The effect a card has when you <strong>Stoke</strong> it. If you play it normally it doesn't count.</dd>
<dt>Kinship</dt>
<dd>The effect works only if you control another Unit of the same race.</dd>
<dt>Rally</dt>
<dd>Once per turn, a Unit costs 1 gem less if you already control a Unit of its race.</dd>
<dt>Accord</dt>
<dd>On a "Choose one" card: if you control a Unit of the named race, resolve both modes.</dd>
<dt>Flank</dt>
<dd>At the start of an attack you rotate this upright Unit, which isn't the attacker: the fighter on your side gets the +1 Power, if written, and the rest of the line resolves immediately. One Flank per side in each attack. A Unit that Flanks can no longer block.</dd>
<dt>Choice on entry</dt>
<dd>When you play the Unit, choose one of the bulleted options: it resolves as soon as the Unit enters. You can't choose an option that would do nothing; if none is left, the Unit simply enters.</dd>
<dt>Echo</dt>
<dd>You can also play the card from your discard pile, paying 1 more gem and without Stoking. Only one Echo per turn. A Tactic played this way then goes to the bottom of your deck.</dd>
<dt>Dismiss</dt>
<dd>With {{max_units}} Units on the field you can play another by putting one of yours in the discard pile. The cost is paid entirely in gems.</dd>
<dt>Break</dt>
<dd>On your turn, outside an attack: the Relic gives the written effect, then goes to the discard pile. It costs no gems.</dd>
<dt>Break on defense</dt>
<dd>When you answer an attack, <strong>instead of</strong> a Reaction: it costs no gems, goes to the discard pile and gives the written effect; you can use all your Guard for Parry. Its permanent effect no longer counts already in that attack. Breaking is not playing a Reaction.</dd>
<dt>Momentum N: +X</dt>
<dd>If you put at least N gems into the attack, +X in this fight. On defense only the gems used for Parry count, not the one that pays for the Reaction.</dd>
<dt>Hunt</dt>
<dd>When it attacks, you may target an enemy Unit, <strong>even an exhausted one</strong>, instead of the Leader. The opponent can still block with another Unit, which becomes the target. The hunted Unit defends with its Power, Parry, a Reaction and Shield, but it doesn't "block": its "when it blocks" effects don't trigger.</dd>
<dt>Fury N: +X</dt>
<dd>+X in the Comparison if you have at least N Scars, counting <strong>all</strong> Scars, upright and fresh. Healing lowers the number.</dd>
<dt>Poacher X</dt>
<dd>When it attacks and its target is a Unit (one that blocks or a hunted one), +X in this fight. It doesn't apply when it's the one blocking.</dd>
<dt>Renewal</dt>
<dd>When it attacks and defeats a Unit, it readies: it can attack again.</dd>
<dt>Exhaust</dt>
<dd>Rotate an upright enemy Unit: until it readies it can't attack or block. Only on your turn and never on the Leader. As an additional cost, "Exhaust one of your Ready Units" rotates one of your own Units instead.</dd>
<dt>Ready (verb)</dt>
<dd>Turns an exhausted Unit upright again. Only on your turn, and at most once per turn for each Unit.</dd>
<dt>Reaction verbs</dt>
<dd>The first word of a Reaction says what it does besides changing the numbers. <strong>Replenish</strong>: you draw. <strong>Recall</strong>: you take back a card from the discard pile. <strong>Repel</strong>: the attacker returns to hand. <strong>Crush</strong>: after the fight you defeat the attacker, or a Relic. <strong>Seal</strong>: the top of the enemy discard pile goes to the bottom of their deck. <strong>Parry</strong>: defense only.</dd>
<dt>⟳</dt>
<dd>Cost symbol: rotate the card. It can be paid only if the card is upright.</dd>
</dl>

## Special cases {#casi-particolari}

**Several effects at the same moment.** First those of the active player, in the order they choose, then those of the defender. An effect that says "may" is optional.

**"When it defeats" and "after the fight".** They trigger at the end of the attack even if the card that has them was defeated in that same attack (even if both Units were defeated), unless the text asks for it to stay in play.

**Automatic checks.** After every action and at the end of every attack you check, in order: whether the game is over; whether a Leader must Awaken (the active player's first); whether there's Guard above the maximum (it goes back to the supply).

**Empty deck.** If you have to draw and your deck is empty, instead of drawing you lose 1 Life (respecting the Cap). If an effect makes you draw several cards, you still lose only one. If your Leader already has 0 Lives, you lose the game.

**Additional costs.** Some cards ask you, besides gems, to pay a cost when you play them: "your Leader loses N Lives" or "Exhaust one of your Ready Units" (you rotate it). If the card says "or", you choose which one to pay.

**Life costs.** If a card asks you to lose Life as a cost and you can't lose all of it (Cap full, 0 Lives or a threshold written on the card), you can't play it.

**One Reaction per game?** No: at most **one per attack**. You can use one in every enemy attack, if you have the Guard gems to pay for them.

**0-cost Reactions.** Some Reactions cost no gems: you can play them even without committing Guard. They always have a printed condition ("Play it only if…") and have no after-the-fight effects.

**Reaction from the Scars.** A Reaction among your upright Scars is played as if it were in your hand. After use it goes to the discard pile. You can also pay for it with another Scar.

**Cards with a choice.** If a card says "Choose one", choose a single option when you play it. The same goes for Units with "**Choice on entry**": the option resolves as soon as they enter, after their "when it enters" effects.

**Returning to play.** A Unit that returns to play from the discard pile enters rotated, and its "when it enters" triggers. It isn't "played", so it doesn't make anything resonate, and it doesn't attack this turn even if you ready it. You can't do it if you already have {{max_units}} Units.

**Exhaust and ready on the opponent's turn.** An effect that Exhausts or readies a Unit works only on your turn: on the opponent's turn it does nothing.

**Empty Tactics.** You can't play a Tactic, or choose one of its options, if it would have nothing to act on.

### What you'll never find on a card

- Cards that cancel other cards or forbid playing them: Reactions modify an attack, they don't cancel it.
- Forced discards from the opponent's hand.
- Effects on the round track or on the Embers the opponent receives.
- Locks that keep a character from readying for more than one turn.
- Dice or coins: luck is only in the draw.
- Life losses on the opponent's turn: no card makes you lose Lives while you defend and none says "the opponent loses Lives". Life costs are paid only in your main phase.
- Draws outside your turn with an empty deck: a card that makes you draw on the opponent's turn always says "if your deck isn't empty".
- :ruota: abilities used outside your main phase: they activate only there.

## Quick reference {#riepilogo-rapido}

<div class="rapido" markdown="1">
<div markdown="1">
#### Turn
1. **Refresh**: (P1) round +1 · Twilight from {{crepuscolo_round}} · Guard to the supply · ready · take your Embers
2. **Draw** 1 (P1 doesn't draw in round 1)
3. **Main phase**: cards, Stoke (1 per turn), abilities, Heal (1 per turn), Break, attacks
4. **End**: Guard (max {{guard_max}}/{{guard_max_awakened}}, +{{guard_alle_corde_bonus}} On the Ropes) · fresh Scars upright · hand max {{hand_limit}}
</div>
<div markdown="1">
#### Attack
1. Declare and rotate · one Flank per side, attacker first
2. <span class="dif">The defender</span> may block with an upright, non-Fresh Unit
3. <span class="att">Attacker</span>: gems face up, +{{forza_per_gemma}}
4. <span class="dif">Defender</span>: Guard, +{{parata_per_gemma}} · max 1 Reaction or broken Relic · 1 Scar can pay 1 gem
5. Comparison: attack ≥ defense hits
6. Outcomes, gems to the supply
</div>
<div markdown="1">
#### Numbers
<p>Lives {{life}} (printed on the Leader) · Toughness {{tempra}}, {{tempra_tarda}} from round {{tempra_tardo}} · Leader Power {{leader_power}}/{{leader_power_awakened}}</p>
<p>Embers = round, max {{brace_max}} · P2 +1 in rounds {{round_g2}}</p>
<p>Cap {{saldo}} fresh ({{saldo_late}} from round {{saldo_late_round}})</p>
<p>Awakening at {{awaken_at_life}} Lives · Units max {{max_units}} · Relics max {{max_relics}}</p>
</div>
<div markdown="1">
#### Victory
<p><strong>On the Ropes</strong>: 0 Lives (1 Life from round {{corde_one_life_round}})</p>
<p><strong>Final blow</strong>: a hit on a Leader On the Ropes with no fresh Scars</p>
<p><strong>Twilight</strong> from round {{crepuscolo_round}}: whoever is On the Ropes loses, otherwise −{{crepuscolo_loss}} Lives each</p>
<p>Tied conditions: the active player loses</p>
</div>
</div>

## Glossary {#glossario}

| Term | Meaning |
|---|---|
| **On the Ropes** | Leader with 0 Lives; from round {{corde_one_life_round}} also with 1 Life |
| **Hit** | An attack on the Leader equal to or greater than its defense |
| **Stoke** | Once per turn: a card from your hand into the discard pile pays 1 gem of the one you're playing. A Reaction also on its own |
| **Embers** | The gems you take on your turn to play cards and attack |
| **Ash** | The effect of a card when you Stoke it |
| **Scar** | A lost Life, face up. **Fresh** (rotated) on the turn it's born, then **upright** |
| **Final blow** | A hit on a Leader On the Ropes with no fresh Scars: victory |
| **Dismiss** | With a full field, playing a Unit you put one of yours in the discard pile |
| **Twilight** | From round {{crepuscolo_round}}, in P1's Refresh: whoever is On the Ropes loses, otherwise −{{crepuscolo_loss}} Lives each |
| **Defender** | The player whose turn it isn't |
| **Flank** | At the start of an attack, another upright Unit rotates to help the fighter |
| **Fresh** | A Unit that just entered: it doesn't attack this turn and doesn't block until your next turn |
| **Guard** | Gems on the Leader, formed in your End and used on the opponent's turn |
| **Echo** | A card you can also play from your discard pile, paying 1 more gem. Once per turn |
| **Commitment** | Gems put face up into an attack, by attacker and defender |
| **Choice on entry** | A Unit with two options: you choose one when you play it and it resolves as soon as it enters |
| **Block** | The defender rotates one of their upright Units, which becomes the target |
| **Parry** | Each committed Guard gem that doesn't pay for a Reaction: +{{parata_per_gemma}} to defense |
| **Character** | A Unit or a Leader |
| **Heal** | Once per turn, 1 Ember: take an upright Scar back into hand |
| **Rally** | Once per turn, a Unit costs 1 gem less if you already control a Unit of its race |
| **Accord** | On a "Choose one" card, if you control a Unit of the named race, resolve both modes |
| **Resonance** | An effect that triggers, once per turn, when you play another card of that type |
| **Awakening** | The Leader turns to its Awakened side when it has {{awaken_at_life}} Lives or fewer |
| **Round** | One turn of P1 plus one turn of P2 |
| **Rotated** | It has already acted: it can't attack, block or use :ruota: |
| **Cap** | Maximum fresh Scars: {{saldo}}, {{saldo_late}} from round {{saldo_late_round}} |
| **Supply** | The common reserve of gems. Spending = putting back in the supply |
| **Kinship** | An effect that works if you control another Unit of the same race |
| **Toughness** | The Leader's defense: {{tempra}}, {{tempra_tarda}} from round {{tempra_tardo}} |
