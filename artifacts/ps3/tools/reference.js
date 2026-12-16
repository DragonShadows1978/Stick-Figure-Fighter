// Prior art — SFF rig.js, animations.js, app.jsx and PS2 reference (2026). PS3 uses 8 exports plus 64 midpoints.
const fs = require('node:fs')
global.window = {}
require(process.cwd() + '/Full_Assets/rig.js')
require(process.cwd() + '/Full_Assets/animations.js')
const {StickRig: rig, StickMoves: moves} = window
const names = JSON.parse(fs.readFileSync(0, 'utf8'))
const grid = []
for (const [move, data] of Object.entries(moves)) {
    for (let i=0; i<72; i++) {
        const u = i<8 ? i/7 : (i-8+.5)/64
        const loop = i>=8 && data.loop
        const j = rig.solvePose(rig.sampleTrack(data.track, u, loop))
        const points = names.map(k => [j[k].x-j.pelvis.x, j[k].y-j.pelvis.y])
        grid.push({move, u, loop, points})
    }
}
process.stdout.write(JSON.stringify({node: process.version, names, grid}))
