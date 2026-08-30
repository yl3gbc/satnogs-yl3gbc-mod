# GitHub push nosūtīšanas kārtība

Šī kārtība ir obligāta visām repozitorija nosūtīšanām.

## Obligātais princips

1. Darbu veic tikai no īstās projekta direktorijas.
2. Pirms nosūtīšanas pārbauda aktīvo zaru un pilno lokālo komita hash.
3. HEAD nosūta uz precīzi norādīto attālo zaru.
4. Attālā zara pilno hash nolasa tieši no GitHub servera ar `git ls-remote`.
5. `LOCAL` un `REMOTE` hash obligāti salīdzina.
6. Nosūtīšana ir sekmīga tikai tad, ja izvadīts `GITHUB_PUSH_TEST: OK`.
7. Beigās pārbauda Git statusu; nesakritības gadījumā darbu uzskata par nepabeigtu.

## Pašreizējais projekts

- Darba direktorija: `/home/yl3gbc/SATNOGS-SISTEMA`
- Zars: `satnogs-ng-uv`
- GitHub Desktop ir tikai speciālās kontroles rīks; `commit` un `push` tajā neveic.
