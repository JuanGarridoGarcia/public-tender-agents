# Documents used by the tests

| File | What it is | SHA-256 |
|---|---|---|
| [BOE-B-2026-41491.pdf](https://www.boe.es/boe/dias/2026/12/18/pdfs/BOE-B-2026-41491.pdf) | Announcement of a tender of Red.es, reference 030/26-AF, published on 18 December 2026. Copied without changes on 22 December 2026 | `ac0a68ae74a4c4c1623011a6c2677b28e0b53b560a6a98ca951cedc4fbc6a85a` |

Fuente de los datos: [Agencia Estatal Boletín Oficial del Estado](https://www.boe.es). The agency does not take part in this project or endorse it.

It is the only PDF of the repository (D-014). T1.3 accepts it by its fingerprint and refuses any other.

`answers/` has what the model answered about that announcement on 22 December 2026, without changes, and the configuration of that day. T1.17 repeats it without paying. The text was written by a model and can be wrong: it is not a source of anything.

## Records of tenders

`months/` has a small part of the monthly files of September and October 2026, downloaded on 22 December 2026. `months/make.py` cuts it from the originals. The records are copied letter by letter, except for the contact persons of each buyer, which are taken out: they are personal data and no test needs them.

| Tender | Why it is here |
|---|---|
| 20139733, a padel court in Yebes | It came twice with the same time and different content (E-013) |
| 19994393, Christmas lights in the ports of Palma and Alcudia | It has two lots, and a company won both. T2.5 compares its values with the ones read by hand |
| 20593407, fresh fish for a hotel in El Hierro | The same entry is in the files of both months |
| 20305387, 20496667 and 20570866 | Taken off the platform. The last one is in both months |

Origen de los datos: Ministerio de Hacienda, Plataforma de Contratación del Sector Público. The Ministry does not take part in this project or endorse it.
