# Products and Inventory — what we record today

A reference for refining requirements. This lists every field the system
currently holds for a **product** and for a **stock item**, and every
drop-down list that exists to fill them in.

Generated directly from the software, not written by hand, so it matches
what actually runs today.

---

## How to read this

**Required** means the system won't save without it. Almost nothing is
required — a product needs only a name and a category. That is deliberate:
a half-known item should still be recordable, and filled in later.

**Entry type** is how it's filled in:

- *Free text* — type anything.
- *Suggested list* — a drop-down that suggests values, **but you can always
  type something new**. Anything you type becomes a suggestion next time.
- *Fixed list* — a drop-down with a set list that can't be added to without
  a change to the software.

---

## 1. Product fields

| Field | What it holds | Required | Entry type |
|---|---|---|---|
| Name | What the item is called. The only thing that must be filled in, besides the category. | **Yes** | Free text |
| Category | The broad group: Beads, Findings, Chains, Charms, Clasps. | **Yes** | Pick from list |
| Subtype | A narrower kind within the category. Choosing 'Other' lets you type your own. | No | Pick from list |
| Subtype (typed) | Holds what you typed when the subtype list didn't have it. | No | Free text |
| Description | Free notes about the item. | No | Free text |
| Shop code | Generated automatically, e.g. BS-7K3QZ4. Never changes. Goes on bin labels and Etsy. | No | Automatic |
| Supplier's code | Whatever code the supplier uses. Two suppliers may use the same one. | No | Free text |
| Material | What it's made of. | No | Suggested list |
| Color | Main color. | No | Suggested list |
| Size | Dimensions, e.g. 8mm or 5x3mm. | No | Suggested list |
| Shape | Round, rondelle, bicone, and so on. | No | Suggested list |
| Finish | Surface treatment — matte, metallic, frosted. | No | Suggested list |
| Hole size | Diameter of the hole. | No | Suggested list *(empty)* |
| Origin | Where it was made, e.g. Czech Republic. | No | Suggested list *(empty)* |
| Strand length | How long a strand is, e.g. 16 inches. | No | Suggested list *(empty)* |
| Count per unit | How many beads on a strand or in a bag. | No | Suggested list *(empty)* |
| Grade | Quality grading, where a supplier gives one. | No | Suggested list *(empty)* |
| Condition | New, vintage, damaged, and so on. | No | Suggested list *(empty)* |
| How it was made | Pressed, lampwork, molded, and so on. | No | Suggested list |
| Design / motif | The pattern or figure — leaf, skull, flower. | No | Suggested list |
| Hole position | Where the hole runs — top-drilled, center-drilled, 2-hole. | No | Suggested list |
| Cut style | Diamond cut, fancy cut, and so on. | No | Suggested list |
| Other attributes | Anything that doesn't fit the fields above, kept as free notes. | No | Free text |
| Photo status | Whether a photo has been attached. | No | Fixed list |
| Status | Active or Archived. Archived items drop out of the lists. | No | Fixed list |
| How it was obtained | Purchased from a supplier, or assembled by you as a finished piece. | No | Fixed list |

### Worth knowing

- **There is no price on a product.** A selling price belongs to a *catalog
  listing*, and what you paid belongs to a *stock item* — the same bead can
  be bought twice at different prices and sold at one.
- **The shop code is generated and permanent.** It can't be edited, because
  by the time anyone would want to, it's on a printed label and on Etsy.
- **Photos** are held separately and can be several per product.

---

## 2. Stock item fields

A *stock item* is one lot you received: these 12 strands, bought on this
date, from this supplier, at this price, kept in this drawer. One product
can have many stock items, and that's normal — buying the same bead twice
gives you two, not one bigger one, because each has its own cost and date.

| Field | What it holds | Required | Entry type |
|---|---|---|---|
| Product | Which product this stock is of. | Yes* | Pick from products |
| Description (unmatched) | Used instead of a product when an item arrived that we couldn't match. | No | Free text |
| Quantity | How many. Allows fractions, e.g. 2.5 ounces. | Yes | Number |
| Unit | What the quantity counts — strands, grams, pieces. | Yes | Pick list |
| Status | Available, reserved, depleted, damaged, unresolved, archived. | Yes | Pick list |
| Received date | When it arrived. | Yes | Date |
| Cost | What this particular lot cost. | No | Number |
| Currency | Currency of that cost. USD throughout at present. | No | Free text |
| Supplier | Who it came from. | No | Pick from vendors |
| Supplier order | The order it arrived against, if there was one. | No | Link |
| Receipt line | The specific line of the delivery it came from. | No | Link |
| Location | Where it's kept — drawer, bin, shelf. | No | Pick from locations |
| Notes | Anything else about this particular lot. | No | Free text |

\* Either a product or a description is needed — not both.

---

## 3. Fixed lists

These can't be added to without a software change.

### Unit — what a quantity counts

bag, container, count, gram, other, ounce, pair, piece, set, strand, tube, unknown

> `lot` also exists but is never offered as a choice — it's used internally
> for costing only.

### Stock status

available, reserved, depleted, damaged, unresolved, archived

---

## 4. Categories and subtypes

5 categories, 51 subtypes. Every product needs a category;
a subtype is optional, and 'Other' lets you type your own.

**Beads** (5)

- Pressed Glass
- Table Cut
- Firepolished/Faceted
- Czech Glass Beads
- Glass Beads

**Findings** (9)

- Stringing Materials
- Wire
- Bails, Cails, & Similar
- Caps, Cones, & Other Ends
- Cabochons
- Head Pins
- Leather Findings
- Metal Findings
- Rhinestones

**Chains** (19)

- 14K Gold Filled
- 14K Rose Gold Filled
- Acrylic Chain
- Black Gold Chain
- Black Gold Plated Link Chain
- Chain By The Foot
- Dangling Hand Wrapped Chain
- Electro-Plated Chain
- Freshwater Pearl Chain by the Foot
- Gemstone Chain
- Gold Chain
- Gold Plated Link Chain
- Hand Wrapped Chains
- Metal Link Chain
- Rose Gold Plated Link Chain
- Silver Chain
- Silver Plated Link Chain
- Stainless Steel
- Sterling Silver

**Charms** (14)

- Focal Beads / Pendants / Connectors
- Bezeled Gemstone Pendants And Connectors
- Bottle, Capsule, & Container Charms & Pendants
- Double Leafed Gemstone Pendants Collection
- Enamel Charms and Pendants
- Gemstone Charms & Pendants
- Glass Charms & Pendants
- Hoops
- Metal Charms & Pendants
- Multicultural Charms & Pendants
- Pearl Charms & Pendants
- Resin Charms & Pendants
- Shell Charms & Pendants
- Tassels

**Clasps** (4)

- Lobster Clasps
- Magnetic Clasps
- Toggles And Clasps
- Designer Clasps

---

## 5. Suggested lists for product attributes

These came from a bead-taxonomy survey Patti compiled from other bead
stores' site maps — product types and attributes only, no product names or
descriptions. They are **suggestions, not limits**: anything typed into one
of these fields is accepted and becomes a suggestion afterwards.

| Attribute | Suggestions |
|---|---|
| Material | 196 |
| Color | 14 |
| Size | 102 |
| Shape | 60 |
| Finish | 6 |
| Hole size | **none yet** |
| Origin | **none yet** |
| Strand length | **none yet** |
| Count per unit | **none yet** |
| Grade | **none yet** |
| Condition | **none yet** |
| How it was made | 23 |
| Design / motif | 37 |
| Hole position | 11 |
| Cut style | 9 |

### Shape (60)

Bar, Barrel, Beam, Bellflower, Bicone, Brick, Briolette, Bugle, Button, Cabochon, Candy Kiss, Chip, Coin, Cone, Crescent, Cube, Dagger, Diamond, Disc, Drop, Flower, Half Moon, Heart, Heishi, Hexagon, Horn, Kite, Leaf, Lentil, Marquise, Melon, Nugget, Octagon, Off Round, Oval, Pear, Pentagon, Petal, Pillow, Pinch Bead, Potato, Pyramid, Rectangle, Rice, Rondelle, Round, Shield, Slice, Spacer, Spade, Spike, Spindle, Square, Star, Teardrop, Thorn, Triangle, Trillion, Tube, Twist

### Size (102)

3mm, 3x2mm, 4mm, 4x3mm, 5-7mm, 5mm, 5x3mm, 5x5mm, 6-8mm, 6/0, 6mm, 6x4mm, 6x5mm, 6x9mm, 7-10mm, 7-9mm, 7mm, 7x14mm, 7x5mm, 8-10mm, 8mm, 8mm+, 8x4mm, 8x6mm, 8x6x3mm, 8x7-20x16mm, 9-11mm, 9mm, 9x18mm, 9x6mm, 10-11mm, 10-12mm, 10-15mm, 10mm, 10x10mm, 10x3mm, 10x6mm, 10x8mm, 11-22mm, 11mm, 11x6mm, 11x7mm, 11x8-14x11mm, 11x8mm, 11x9mm, 12-15mm, 12-19mm, 12mm, 12x10mm, 12x21-15x26mm, 12x6mm, 12x8mm, 12x9mm, 13mm, 13x11mm, 13x12mm, 13x13mm, 13x8mm, 13x9mm, 14mm, 14x10mm, 14x11mm, 14x6mm, 14x7mm, 14x8mm, 15mm, 15x11mm, 15x12mm, 15x15x15mm, 16 Gauge, 16mm, 16x12mm, 16x14mm, 16x5mm, 17-18mm, 17x12mm, 17x14mm, 17x7mm, 18 Gauge, 18mm, 18x11mm, 18x12mm, 18x15mm, 19x12mm, 19x9mm, 20 Gauge, 20-33mm, 20mm, 20x12mm, 20x16mm, 20x17mm, 22 Gauge, 22mm, 22x11mm, 22x8mm, 23mm, 23x5mm, 24 Gauge, 25x10mm, 26 Gauge, 28 Gauge, 34mm+

### Material (196)

Acrylic, Actinolite, Afghanite, African Turquoise Jasper, Agalmatolite, Agate, Amazonite, Amber, Amethyst, Ametrine, Ammolite, Ammonite Fossil, Andalusite, Andesine, Angelite, Apatite, Aquamarine, Aragonite, Aura Quartz, Auralite, Australian Opal, Aventurine, Azurite, Beryl, Bi-Colored Quartz, Biotite, Black Spinel, Blood Stone, Bloodstone, Blue Peruvian Opal, Bone, Botswana Agate, Brass, Bronzite, Bumblebee Jasper, Calcite, Carnelian, Cat's Eye (Chrysoberyl), Cat's Eye Quartz, Cat's Eye Stone, Celestite, Chalcedony, Charoite, Chrome Diopside, Chrysocolla, Chrysoprase, Chrysotine, Cinnabar, Citrine, Clear Quartz, Coal Crystal, Copper, Coral, Coral Fossil, Corundum, Cubic Zirconia, Cuprite, DZi, Denim Blue Opal, Diopside, Dioptase, Druzy, Dumortierite, Emerald, Epidote, Ethiopian Opal, Feldspar, Ferrous Quartz, Fire Opal, Fluorite, Fossil, Freshwater Pearl, Gabbro, Garnet, Glass, GlowStone, Goldstone, Green Onyx, Grossular Garnet, Hawkeye Stone, Hematite, Hemimorphite, Hessonite Garnet, Hokutolite, Honey Opal, Hornblende, Howlite, Hypersthene, Idocrase, Indigo Gabro, Iolite, Jade, Jadeite, Jasper, K2, Kunzite, Kyanite, Labradorite, Lapis, Lapis Lazuli, Larimar, Lava, Lava Stone, Leather, Lemon Quartz, Leopardskin Jasper, Lepidocrocite, Lepidolite, Llanite, Lodalite, Magnesite, Malachite, Marble, Metal, Mexican Fire Opal, Moldavite, Mookaite, Mookaite Jasper, Moonstone, Morganite, Moss Aquamarine, Mossy Amethyst, Mother of Pearl, Natrolite, Natural Chalcedony, Natural Crystal, Obsidian, Ocean Jasper, Onyx, Opal, Opalite, Pearl, Peridot, Phlogopite, Phosphosiderite, Picture Jasper, Pietersite, Pink Amethyst, Pink Peruvian Opal, Plastic, Polymer Clay, Porcelain, Prehnite, Pyrite, Quartz, Quartzite, Rainbow Moonstone, Rainforest Stone, Resin, Rhodochrosite, Rhodolite Garnet, Rhodonite, Rhyolite, Rose Quartz, Rubber, Ruby, Ruby in Zoisite, Rutilated Quartz, Sandstone, Sapphire, Sea Sediment, Selenite, Seraphinite, Serpentine, Shell, Shungite, Silver, Smoky Quartz, Snowflake Obsidian, Sodalite, Solar Quartz, Spessartite Garnet, Spinel, Stone Serpentine, Strawberry Quartz, Sugilite, Sunstone, Tanzanian Green Opal, Tanzanite, Terahertz Stone, Thulite, Tiger Eye, Tiger Eye Stone, Tiger Iron, Topaz, Tourmalinated Quartz, Tourmaline, Tsavorite Garnet, Turkish Chalcedony, Turquoise, Unakite, Variscite, Verdite, Wood, Zircon, Zoisite

### Color (14)

Black, Blue, Brown, Golden, Green, Grey, Multi Color, Orange, Pink, Purple, Red, Rose Gold, White, Yellow

### Finish (6)

Corrugated, Frosted, Matte, Metallic, Stardust, Waxed

### How it was made (23)

Antiqued, Bezel Set, Carved, Embossed, Enamel Plated, Faceted, Fire-Polished / Faceted, Gold Plated, Hammer Faceted, Hand Carved, Hand Cut, Hand Faceted, Hand Wrapped, Lampwork, Laser Etched, Leafed, Micro Faceted, Millefiori, Pressed Glass, Silver Plated, Table Cut, Tumbled, Wire Wrapped

### Design / motif (37)

Aster, Bee, Bird, Cat, Chili Pepper, Coffee Bean, Cross, Dice, Domino, Dragonfly, Dutch Clog, Egyptian Cartouche, Egyptian Cat, Fish, Fossil, Goddess, Greek Key, Ladybug, Lotus, Moon Face, Nautilus, Owl, Pig, Pine Cone, Quilted, River, Scarab, Snail, Star, Starburst, Sugar Skull, Sun, Sunburst, Swallow, Triangle Motif, Tree of Life, Yin Yang

### Hole position (11)

2-Hole, Alternate Hole, Center-Drilled, Corner-Drilled, Diagonal Hole, Double-Drilled, Large Hole, Short Hole, Side-Drilled, Straight-Drilled, Top-Drilled

### Cut style (9)

Central Cut, Chopped, Diamond Cut, Fancy Cut, Gem Cut, Grooved, Pineapple Cut, Saturn Cut, Scalloped

---

## 6. Attributes with no suggestions yet

6 of the 15 attribute fields have no suggested values at all.
They work — you can type into them — but the drop-down is empty until
values appear on real products.

- **Hole size** — Diameter of the hole.
- **Origin** — Where it was made, e.g. Czech Republic.
- **Strand length** — How long a strand is, e.g. 16 inches.
- **Count per unit** — How many beads on a strand or in a bag.
- **Grade** — Quality grading, where a supplier gives one.
- **Condition** — New, vintage, damaged, and so on.

> **Worth a decision:** are these worth seeding with a starting list, the
> way the others were? Or are they genuinely free-form, where a fixed list
> would get in the way more than it helps?

---

## Questions this raises

Things to think about while refining requirements:

1. **Are any of the 15 attributes ones you'd never use?** Each one is a
   field on the product form and a column the importer tries to fill.
2. **Is anything missing?** Adding an attribute is a real change — it
   touches the form, the importer and the database — but an early one is
   much cheaper than a late one.
3. **Do the categories match how you actually group things?** The five
   above came from other shops' websites, not from your stock.
4. **Are the subtype lists right?** Chains has 19 and Clasps has 4, which
   may say more about the shops surveyed than about how you'd divide them.
5. **Should the six empty attributes get starting lists?**

---

<sub>Generated by `python -m scripts.make_requirements_reference`. Re-run it after any change to the product or inventory fields.</sub>

