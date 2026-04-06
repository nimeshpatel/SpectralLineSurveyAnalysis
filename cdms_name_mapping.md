# LaTeX to CDMS Molecule Name Mapping

Mapping of molecule names from LaTeX notation to exact CDMS database names,
for use with spectuner's `set_ident_species()`.

| LaTeX | CDMS name | Notes |
|---|---|---|
| CO | `CO` | |
| $^{13}$CO | `C-13-O` | |
| C$^{17}$O | `CO-17` | |
| C$^{18}$O | `CO-18` | |
| CN | `CN` | |
| $^{13}$CN | `C-13-N` | |
| CS | `CS` | |
| C$^{33}$S | `CS-33` | |
| C$^{34}$S | `CS-34` | |
| SiO | `SiO` | |
| $^{29}$SiO | `Si-29-O` | |
| SiS | `SiS` | |
| $^{29}$SiS | `Si-29-S` | |
| Si$^{34}$S | `SiS-34` | |
| SiC$_2$ | `SiCC` | cyclic c-SiC$_2$ |
| $^{29}$SiC$_2$ | `Si-29-CC` | |
| Si$^{13}$CC | `SiC-13-C` | |
| CCH | `CCH` | |
| $^{13}$CCH | `C-13-CCH` | |
| l-C$_3$H | `C3H` | linear form |
| c-C$_3$H | `c-C3H` | |
| c-C$_3$H$_2$ | `c-C3H2` | |
| C$^{13}$CCCH | `C-13-CCCH` | ambiguous — interpreted as l-C$_3$H with $^{13}$C on C1; if you meant a C$_4$H isotopologue, use `CC-13-C4H` instead |
| C$_4$H | `CCCCH` | |
| l-C$_5$H | `C5H` | |
| C$_6$H | `C6H` | |
| C$_2$S | `CCS` | |
| C$_3$S | `CCCS` | |
| C$_3$N | `CCCN` | |
| CH$_3$CN | `CH3CN` | |
| CH$_3^{13}$CN | `CH3C-13-N` | $^{13}$C on nitrile carbon |
| HCN | `HCN` | |
| H$^{13}$CN | `HC-13-N` | |
| HC$^{15}$N | `HCN-15` | |
| H$^{13}$C$^{15}$N | `HC-13-N-15` | |
| HNC | `HNC` | |
| HN$^{13}$C | `HNC-13` | |
| HC$_3$N | `HCCCN` | |
| H$^{13}$CCCN | `HC-13-CCN` | $^{13}$C on C1 |
| HC$^{13}$CCN | `HCC-13-CN` | $^{13}$C on C2 |
| HCC$^{13}$CN | `HCCC-13-N` | $^{13}$C on C3 (CDMS suffix `-13-N` here means $^{13}$C adjacent to N) |
| HC$_5$N | `HCCCCCN` | |
| HC$_7$N | `HCCCCCCCN` | |
| H$^{13}$CCCCCN | `HC-13-CCCCN` | |
| H$_2$CO | `H2CO` | |
| H$_2$C$^{18}$O | `H2CO-18` | |
| H$_2$CS | `H2CS` | |
| HCO$^+$ | `HCO+` | |
| HCO | `HCO` | |
| HCP | `HCP` | |
| CP | `CP` | |
| PN | `PN` | |
| NS | `NS` | |
| NaCN | `NaCN,NaNC` | CDMS combines NaCN and NaNC as one entry |
| NaCl | `NaCl` | |
| MgNC | `MgNC` | |
| $^{26}$MgNC | *(not found in CDMS)* | absent from cdms_sqlite__official-version__2024-01-01.db |
| AlF | `AlF` | |
| AlCl | `AlCl-35` | $^{35}$Cl isotopologue; add `AlCl-37` for $^{37}$Cl |

## Notes

- CDMS database used: `cdms_sqlite__official-version__2024-01-01.db`
- When a base species name is passed to spectuner, it automatically includes
  all vibrational states (v=0, v=1, ...) present in the database for that species.
- Isotopologues must be listed explicitly as separate entries.
- NaCl in CDMS has both `NaCl-35` and `NaCl-37` (isotope-specific) as well as
  a plain `NaCl` entry which covers the natural mixture.
- AlCl has no plain `AlCl` entry — isotopologue-specific names must be used.
