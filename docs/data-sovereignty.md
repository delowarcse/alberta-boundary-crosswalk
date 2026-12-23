# Indigenous data sovereignty and OCAP

Boundary crosswalks are often built to compare health, social or service indicators across communities, including First Nations and Metis communities. This page sets out what this project does and does not do with geographies that describe Indigenous lands, and why.

## OCAP

The First Nations principles of OCAP (ownership, control, access and possession) hold that First Nations communities own information about themselves, control how it is collected, used and shared, decide who may access it, and should have physical possession of it. OCAP is a registered trademark of the First Nations Information Governance Centre (FNIGC); see [fnigc.ca](https://fnigc.ca/ocap-training/) for the principles in their own words. Metis and Inuit organizations have their own data governance principles, and the CARE principles (collective benefit, authority to control, responsibility, ethics) describe similar commitments internationally.

## What this project contains

- **Boundaries only, from public federal and provincial sources.** First Nations reserves appear because they are census subdivisions in Statistics Canada's public 2021 boundary files: 83 Indian reserves (type IRI) and 3 Indian settlements (type S-E) in Alberta. No boundary was digitized, corrected or inferred here.
- **Metis Settlements are not separate units.** The eight Metis Settlements are not census subdivisions in the 2021 file used here; their land is counted within other census subdivisions, so these crosswalks cannot report on them separately. Their boundaries are not added from another source.
- **Public census counts only.** Population and private dwelling counts come from the published 2021 Census Profile. Some reserves were incompletely enumerated in 2021 or have suppressed counts; those blanks are kept as blanks, never filled with zero or an estimate.
- **No health, service or community-owned data.** Health zone and local geographic area boundaries, and any indicator about health or services, are left out on purpose.

## What the crosswalks show about reserves

Reserves sit inside census divisions and FSAs like any other census subdivision, so the census-based crosswalks treat them the same way. The school authority crosswalks are different: education on reserve is a federal and First Nation responsibility, not part of provincial school authorities, and the quality report shows exactly that. In the census subdivision to public school authority crosswalk, Blood 148A overlaps no school authority and Blood 148 and Stoney 142, 143, 144 have under 2% of their area inside one. These are listed as partly covered units, which is correct, not an error to be fixed by forcing them into a school authority.

## Using the crosswalks with community data

If you use these crosswalks to place data about First Nations, Metis or Inuit people on another geography:

- Ask whose data it is first. Data about a community should be used with that community's permission and under its governance, whatever its licence says.
- Do not use population weights to estimate counts for a reserve or settlement from a larger area. A reserve's share of a postal area's people tells you nothing about how an indicator is distributed between the reserve and its neighbours.
- Expect small numbers. Indicators for small communities moved through a crosswalk can identify people even when the source table did not; apply suppression after interpolation, not only before it.
- Report the method. Say which weights were used and link the quality report, so readers can see which communities were split or only partly covered.

This page is a note from the author of a technical tool, not guidance from any First Nation, Metis or Inuit organization. Corrections are welcome through an issue or pull request.
