# Provenance CSV et PCAP · CICIoT2023

**68 fichiers CSV contrôlés, 68 noms de PCAP candidats, 0 dérivation confirmée individuellement, 0 session de capture confirmée.** Le split du projet sépare les fichiers et l’indépendance des sessions reste inconnue.

## Preuves consultées le 20 novembre 2026

| Source | Observation |
| --- | --- |
| [Page officielle CIC/UNB](https://www.unb.ca/cic/datasets/iotdataset-2023.html) et [article de présentation, version publiée](https://doi.org/10.3390/s23135941) | Le corpus publie les captures et les caractéristiques extraites. La section 4 décrit le découpage des captures pour l’extraction et la suppression de l’horodatage des variables utilisées pour les expériences. |
| README.pdf du téléchargement CIC, SHA-256 `01bdf30343455fb6d252ec415da19d5d8b1c3add16b09d63598be870fe2a057d` | Le sous-dossier CSV contient les caractéristiques des PCAP correspondants. Le sous-dossier MERGED_CSV contient des fichiers fusionnés, mélangés et annotés. Le pilote utilise CSV. |
| README_CSV.pdf du téléchargement CIC, SHA-256 `76d79460e416b88a28e9db3573255ea5fb5fca836fc2e3d3f794a4df2b9e7e98` | Confirme la dérivation générale PCAP → CSV. Le README mélange des descriptions de distributions. Les en-têtes du ZIP font foi pour cette sélection. |
| [Index du miroir tiers](https://huggingface.co/datasets/somnath0100/CICIoT2023Small/blob/8a0e06d647839aca674fd3ba2e308a20710f2c3a/README.md) et [chemins PCAP déclarés à la même révision](https://huggingface.co/datasets/somnath0100/CICIoT2023Small/blob/8a0e06d647839aca674fd3ba2e308a20710f2c3a/.gitattributes) | Les 68 chemins candidats figurent dans l’index. Parmi eux, 36 figurent aussi dans le registre de chemins du miroir. Ces chemins corroborent les noms. Ce contrôle concerne les métadonnées du miroir. |
| [Portail du corpus](https://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/) | L’index officiel PCAP n’a pas pu être ouvert depuis cette session. Aucun PCAP n’a été transféré pour cette vérification. |

Le contrôle local a recalculé le SHA-256 de `CSV.zip` (`e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd`) et des 68 entrées retenues. Les empreintes et tailles concordent avec le manifeste observé. Le ZIP contient 309 CSV et aucun fichier PCAP. Les 68 en-têtes locaux partagent les mêmes 39 colonnes. `IAT` désigne un intervalle entre arrivées. Il ne fournit ni horodatage absolu ni identifiant de session. Les 68 fichiers n’ont pas de colonne de label et les classes du pilote viennent des dossiers.

## Lire le tableau

[CSV_PCAP_PROVENANCE.csv](CSV_PCAP_PROVENANCE.csv) contient le chemin du CSV, son empreinte, le PCAP candidat et la nature de la corroboration. Pour proposer un candidat, on retire le suffixe `.csv` et conserve le dossier source sous `PCAP/`, puis on recoupe avec le miroir. Les champs d’empreinte PCAP original et de session restent vides.

| Dossier | CSV | Chemin dans le registre du miroir | Index du miroir seul |
| --- | ---: | ---: | ---: |
| Benign_Final | 4 | 4 | 0 |
| DDoS-ICMP_Flood | 27 | 14 | 13 |
| DDoS-SYN_Flood | 16 | 16 | 0 |
| DDoS-UDP_Flood | 21 | 2 | 19 |
| **Total** | **68** | **36** | **32** |

Les fichiers numérotés, les classes et les noms de capture peuvent regrouper ou découper un même enregistrement. Pour un split par session, il faut un identifiant de campagne ou de capture d’origine, avec les dérivations vers les fichiers publiés. Commencer par chercher le registre de session côté éditeur. S’il existe, enregistrer pour chaque CSV le PCAP source et son empreinte, le groupe parent et la preuve de rattachement. Refaire ensuite l’audit de chevauchement par groupe avant le prochain benchmark.

`check_provenance.py` a utilisé cinq chemins, dans l’ordre : ZIP source, manifeste JSON du pilote 68, README brut du miroir, .gitattributes brut du miroir et dossier de sortie. Il a vérifié les chemins, en-têtes, tailles et SHA-256. `provenance-verification.json` conserve le résumé. Le ZIP et les fichiers de données restent locaux.

