#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gioco di Blackjack in solitario (CLI)
------------------------------------
- Linguaggio: Python 3 (nessuna libreria esterna)
- Regole principali:
  * Un solo giocatore contro il banco.
  * Shoe di default: 6 mazzi standard (52 carte ciascuno).
  * Il banco STA su tutti i 17 (anche soft 17).
  * Blackjack naturale paga 3:2.
  * Niente assicurazione; raddoppio consentito solo sulle prime due carte.
  * Niente split (per semplicità). 

Comandi durante la mano:
  (H)it = carta, (S)tand = stai, (D)ouble = raddoppia (se consentito), (Q)uit = esci dal gioco

Puoi modificare le COSTANTI nella sezione CONFIG per cambiare regole.
"""
from __future__ import annotations
import random
from dataclasses import dataclass, field
from typing import List, Tuple

# ==========================
# CONFIG
# ==========================
DECKS = 6               # numero di mazzi nello shoe
MIN_BET = 10            # puntata minima
BLACKJACK_PAYOUT = (3, 2)  # 3:2
DEALER_STANDS_SOFT_17 = True
RESHUFFLE_PENETRATION = 0.75  # quando consumiamo il 75% delle carte, si rimescola

# ==========================
# MODELLO CARTE
# ==========================
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["♠", "♥", "♦", "♣"]

@dataclass
class Card:
    rank: str
    suit: str

    @property
    def value(self) -> int:
        if self.rank in ("J", "Q", "K", "10"):
            return 10
        if self.rank == "A":
            return 11  # gestiremo l'asso come 11 o 1 nella mano
        return int(self.rank)

    def __str__(self) -> str:
        return f"{self.rank}{self.suit}"

class Shoe:
    def __init__(self, decks: int = DECKS):
        self.decks = decks
        self.cards: List[Card] = []
        self._build_and_shuffle()

    def _build_and_shuffle(self):
        self.cards = [Card(rank, suit) for _ in range(self.decks) for suit in SUITS for rank in RANKS]
        random.shuffle(self.cards)

    def needs_reshuffle(self) -> bool:
        consumed = 1 - (len(self.cards) / (52 * self.decks))
        return consumed >= RESHUFFLE_PENETRATION

    def draw(self) -> Card:
        if not self.cards:
            self._build_and_shuffle()
        if self.needs_reshuffle():
            print("\n— Rimescolo lo shoe… —\n")
            self._build_and_shuffle()
        return self.cards.pop()

@dataclass
class Hand:
    cards: List[Card] = field(default_factory=list)
    doubled: bool = False

    def add(self, card: Card):
        self.cards.append(card)

    def values(self) -> Tuple[int, int]:
        """Restituisce (miglior_valore, valore_minimo) gestendo gli assi.
        miglior_valore è il totale più alto <= 21 se possibile, altrimenti il totale minimo.
        """
        total = sum(c.value for c in self.cards)
        aces = sum(1 for c in self.cards if c.rank == "A")
        # scala gli assi da 11 a 1 finché serve
        while total > 21 and aces:
            total -= 10
            aces -= 1
        # valore_minimo: tutti gli assi contati a 1
        min_total = sum(1 if c.rank == "A" else c.value for c in self.cards)
        return total, min_total

    def best_total(self) -> int:
        return self.values()[0]

    def is_blackjack(self) -> bool:
        return len(self.cards) == 2 and self.best_total() == 21

    def is_busted(self) -> bool:
        return self.best_total() > 21

    def can_double(self) -> bool:
        return len(self.cards) == 2 and not self.doubled

    def show(self, hide_first: bool = False) -> str:
        if hide_first and self.cards:
            return f"[??] {' '.join(str(c) for c in self.cards[1:])}"
        return ' '.join(str(c) for c in self.cards)

# ==========================
# LOGICA DI GIOCO
# ==========================
class BlackjackGame:
    def __init__(self):
        self.shoe = Shoe(DECKS)
        self.bankroll = 200  # saldo iniziale

    def prompt_bet(self) -> int:
        while True:
            try:
                bet_str = input(f"Scegli la puntata (min {MIN_BET}, saldo {self.bankroll}). Invio per {MIN_BET}: ").strip()
                if bet_str == "":
                    bet = MIN_BET
                else:
                    bet = int(bet_str)
                if bet < MIN_BET:
                    print(f"La puntata minima è {MIN_BET}.")
                    continue
                if bet > self.bankroll:
                    print("Non hai abbastanza saldo.")
                    continue
                return bet
            except ValueError:
                print("Inserisci un numero valido.")

    def deal_initial(self) -> Tuple[Hand, Hand]:
        player = Hand()
        dealer = Hand()
        player.add(self.shoe.draw())
        dealer.add(self.shoe.draw())
        player.add(self.shoe.draw())
        dealer.add(self.shoe.draw())
        return player, dealer

    def dealer_play(self, dealer: Hand):
        # Il banco sta su tutti i 17 (anche soft) se DEALER_STANDS_SOFT_17
        while True:
            total, min_total = dealer.values()
            if total > 21:
                break
            if total > 17:
                break
            if total == 17:
                # determinare se 17 è soft: se min_total <= 7 e total == 17 significa che un asso è contato 11
                is_soft_17 = (total == 17 and min_total <= 7)
                if DEALER_STANDS_SOFT_17 or not is_soft_17:
                    break
            dealer.add(self.shoe.draw())

    def settle(self, player: Hand, dealer: Hand, bet: int) -> int:
        # ritorna la variazione di bankroll
        if player.is_blackjack() and not dealer.is_blackjack():
            win = bet * BLACKJACK_PAYOUT[0] // BLACKJACK_PAYOUT[1]
            print(f"\n🎉 Blackjack! Vinci {win}.")
            return win
        if dealer.is_blackjack() and not player.is_blackjack():
            print("\n❌ Il banco fa Blackjack.")
            return -bet
        if player.is_busted():
            print("\n💥 Sballi. Perdi la puntata.")
            return -bet
        if dealer.is_busted():
            win = bet if not player.doubled else bet
            print("\n✅ Il banco sballa. Vinci la puntata.")
            return win

        pt = player.best_total()
        dt = dealer.best_total()
        if pt > dt:
            win = bet
            print(f"\n✅ {pt} contro {dt}. Vinci {win}.")
            return win
        if pt < dt:
            print(f"\n❌ {pt} contro {dt}. Perdi {bet}.")
            return -bet
        print(f"\n➖ Pareggio a {pt}. Push, nessuna variazione.")
        return 0

    def play_hand(self) -> bool:
        print("\n==============================")
        print(f"Saldo: {self.bankroll}")
        bet = self.prompt_bet()
        player, dealer = self.deal_initial()

        print(f"Le tue carte: {player.show()}  (totale: {player.best_total()})")
        print(f"Banco: {dealer.show(hide_first=True)}")

        # Controllo Blackjack subito
        if player.is_blackjack() or dealer.is_blackjack():
            print("\n--- Rivelazione immediata ---")
            print(f"Banco mostra: {dealer.show()}  (totale: {dealer.best_total()})")
            delta = self.settle(player, dealer, bet)
            self.bankroll += delta
            return self.bankroll >= MIN_BET and self.bankroll > 0

        # Turno del giocatore
        while True:
            pt = player.best_total()
            if pt >= 21:
                break
            actions = "[H]it, [S]tand"
            if player.can_double() and self.bankroll >= bet:
                actions += ", [D]ouble"
            actions += ", [Q]uit"
            choice = input(f"Azione? {actions}: ").strip().lower()
            if choice in ("h", "hit"):
                card = self.shoe.draw()
                player.add(card)
                print(f"Peschi: {card}  → totale {player.best_total()}")
                if player.is_busted():
                    break
            elif choice in ("s", "stand"):
                break
            elif choice in ("d", "double") and player.can_double() and self.bankroll >= bet:
                self.bankroll -= bet  # metti l'altra metà subito
                bet *= 2
                player.doubled = True
                card = self.shoe.draw()
                player.add(card)
                print(f"Raddoppio: peschi {card}  → totale {player.best_total()}")
                break
            elif choice in ("q", "quit"):
                return False
            else:
                print("Scelta non valida.")

        # Se il giocatore non ha sballato, tocca al banco
        print("\n--- Turno del banco ---")
        print(f"Banco mostra: {dealer.show()}  (totale: {dealer.best_total()})")
        if not player.is_busted():
            self.dealer_play(dealer)
            print(f"Banco finale: {dealer.show()}  (totale: {dealer.best_total()})")
        else:
            print("Salto il turno del banco: il giocatore ha sballato.")

        delta = self.settle(player, dealer, bet)
        self.bankroll += delta

        if self.bankroll < MIN_BET:
            print("\nSei sotto la puntata minima. Partita terminata.")
            return False
        return True

    def run(self):
        print("\nBenvenuto al Blackjack in solitario! ✨")
        print("Comandi: H = carta, S = stai, D = raddoppio (se possibile), Q = esci")
        print(f"Regole: banco sta su tutti i 17 • Blackjack paga {BLACKJACK_PAYOUT[0]}:{BLACKJACK_PAYOUT[1]} • Shoe: {DECKS} mazzi\n")
        playing = True
        while playing:
            if self.bankroll <= 0:
                print("Hai finito i fondi. Grazie per aver giocato!")
                break
            playing = self.play_hand()
        print("\nCiao! 👋")

if __name__ == "__main__":
    game = BlackjackGame()
    game.run()
