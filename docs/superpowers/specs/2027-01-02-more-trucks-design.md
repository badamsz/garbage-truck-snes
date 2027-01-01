# Front loader and rear loader: design

Asked for: a front loader that picks up dumpsters, and a rear loader with a
garbage pickup person. The rest are the builder's calls.

- **Choosing:** a new menu row with three truck pictures, under the streets. The
  truck in the picture below changes at once. All six colors work on all trucks.
- **Side loader:** as before.
- **Front loader:** dumpsters instead of bins. Stop behind the dumpster; the forks
  lift it over the cab into the top. A bad grab pushes the dumpster over.
- **Rear loader:** a helper rides on the back step. Pull past the bin; the helper
  hops off, lifts it into the back, and hops on again. A bad stop and the helper
  bumps it over. At the dump the helper stands in front and cheers.
- **Same for all:** timing, difficulty rules, weather, dump and party.
- The view sits further back for the rear loader and further ahead for the front
  loader, so what matters is on screen.
- **Sprites:** each truck has its own 384-tile sheet, loaded with the screen off,
  and its own set of pictures streamed during play (box and lift arm).

## Tipping floor

Asked for: an optional mini-game pushing the dumped trash with a front loader.

- After tipping out, the scene changes to inside the recycling centre. A little
  wheel loader faces right, like the truck: Right (or any big button) pushes,
  Left backs up with a beep, Up and Down change lane.
- Trash in front of the bucket moves with it and drops into the pit on the right.
  Trash only ever moves towards the pit, so nothing can get stuck.
- More bins emptied means more trash. All gone: on to the party.
- **Optional:** Start skips to the party at any time, and the party comes by
  itself after 15 quiet seconds. It never affects stars.
