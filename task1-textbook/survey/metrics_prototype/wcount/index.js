var n = {paths: 0, pruned: 0, infers: 0, inner_leaves: 0};
module.exports = {
  path: function() { n.paths += 1; return true; },
  pruned: function() { n.pruned += 1; return true; },
  infer: function() { n.infers += 1; return true; },
  leaf: function() { n.inner_leaves += 1; return true; },
  get: function() { return n; }
};
