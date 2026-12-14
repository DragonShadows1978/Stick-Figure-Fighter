// Prior art — SFF Full_Assets/rig.js, animations.js, app.jsx (2026).
// PS2 adds the order's 64 extra times and draw phases to the eight export times.
const fs = require('node:fs')
global.window = {}
require(process.cwd() + '/Full_Assets/rig.js')
require(process.cwd() + '/Full_Assets/animations.js')
const rig = window.StickRig
const moves = window.StickMoves
const request = JSON.parse(fs.readFileSync(0, 'utf8'))
function solve(move, u, loop = moves[move].loop) {
    const pose = rig.sampleTrack(moves[move].track, u, loop)
    const joints = rig.solvePose(pose)
    const points = request.joints.map(k => [joints[k].x, joints[k].y])
    return {move, u, loop, points}
}
const grid = []
for (const move of Object.keys(moves)) {
    for (let i=0; i<8; i++) grid.push(solve(move, i/7, false))
    for (let i=0; i<64; i++) grid.push(solve(move, (i+.5)/64))
}
const extra = request.phases.map(([move, u]) => solve(move, u))
process.stdout.write(JSON.stringify({node: process.version, joints: request.joints, grid, extra}))
