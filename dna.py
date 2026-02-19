import random


class DNA:
    """Genetic blueprint for a creature. Each gene affects behavior and appearance."""

    GENE_RANGES = {
        "speed": (0.5, 3.0),
        "vision_radius": (30.0, 150.0),
        "size": (3.0, 15.0),
        "metabolism": (0.1, 1.0),
        "aggression": (0.0, 1.0),
        "color_r": (30.0, 255.0),
        "color_g": (30.0, 255.0),
        "color_b": (30.0, 255.0),
    }

    MUTATION_SIGMA = 0.08  # Mutation strength as fraction of gene range

    def __init__(self, genes=None):
        self.genes = genes if genes else self._random_genes()

    @staticmethod
    def _random_genes():
        return {
            gene: random.uniform(lo, hi)
            for gene, (lo, hi) in DNA.GENE_RANGES.items()
        }

    def mutate(self):
        """Return a new DNA with small gaussian mutations on each gene."""
        new_genes = {}
        for gene, value in self.genes.items():
            lo, hi = DNA.GENE_RANGES[gene]
            sigma = (hi - lo) * DNA.MUTATION_SIGMA
            new_val = value + random.gauss(0, sigma)
            new_genes[gene] = max(lo, min(hi, new_val))
        return DNA(new_genes)

    def get(self, gene):
        return self.genes[gene]

    @property
    def color(self):
        return (
            int(max(0, min(255, self.genes["color_r"]))),
            int(max(0, min(255, self.genes["color_g"]))),
            int(max(0, min(255, self.genes["color_b"]))),
        )
