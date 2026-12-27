<!-- literature-map:generated -->

# Neural Quantum States

## Variational ground states

### [Solving the quantum many-body problem with artificial neural networks](<https://arxiv.org/pdf/1606.02318v1>)

Giuseppe Carleo, Matthias Troyer · 2017

Can a compact neural network represent a quantum state of many spins? Carleo and Troyer used a restricted Boltzmann machine to represent the wave function and minimised its energy. For an 80-spin transverse-field Ising chain, they achieved a relative ground-state energy error of about one part per million, even at the critical field.

Source · arXiv v1, Figs. 3 and 4 and accompanying text

## Representation and entanglement

### [Quantum Entanglement in Neural Network States](<https://arxiv.org/pdf/1701.04844v3>)

Dong-Ling Deng, Xiaopeng Li, S. Das Sarma · 2017

How does the range of network connections constrain entanglement? The authors prove that a restricted Boltzmann machine with fixed-range connections obeys an area law for entanglement entropy. With long-range connections, they construct a spin chain whose entanglement entropy grows linearly with the length of a contiguous block.

Source · arXiv v3, Theorems 1 and 2

### [Equivalence of restricted Boltzmann machines and tensor network states](<https://arxiv.org/pdf/1701.04831v2>)

Jing Chen, Song Cheng, Haidong Xie, Lei Wang, Tao Xiang · 2018

How much information does a restricted Boltzmann machine encode? The authors give an algorithm for converting it into a tensor network. In their matrix product state construction, the number of index combinations to retain can grow rapidly when several long-range connections cross the same cut.

Source · arXiv v2, Fig. 2 and Algorithm 1

### [Entanglement Features of Random Neural Network Quantum States](<https://arxiv.org/pdf/2203.00020v2>)

Xiao-Qi Sun, Tamra Nebabu, Xizhi Han, Michael O. Flynn, Xiao-Liang Qi · 2022

Do neighbouring levels in the entanglement spectrum of a random neural quantum state repel each other? Pooling levels from different symmetry sectors gives spacings that look nearly uncorrelated. Within a single spin-flip sector, some tests reveal level repulsion.

Source · arXiv v2, pp. 12–13, Fig. 12

## Autoregressive sampling

### [Deep Autoregressive Models for the Efficient Variational Simulation of Many-Body Quantum Systems](<https://arxiv.org/pdf/1902.04057v3>)

Or Sharir, Yoav Levine, Noam Wies, Giuseppe Carleo, Amnon Shashua · 2020

How can a sampler avoid getting stuck in one magnetisation sector? The network predicts the conditional probability of each spin in sequence, generating independent configurations directly. On a 12 × 12 Ising lattice, the samples covered both magnetisation directions and the mean total magnetisation was close to the expected value of zero.

Source · arXiv v3, pp. 3–4, Fig. 2

### [Recurrent neural network wave functions](<https://arxiv.org/pdf/2002.02973v4>)

Mohamed Hibat-Allah, Martin Ganahl, Lauren E. Hayward, Roger G. Melko, Juan Carrasquilla · 2020

Can a recurrent neural network preserve long-range correlations while generating one spin at a time? The network carries information about earlier spins through its hidden state. On a critical Ising chain, its spin correlations and entanglement entropy agreed with density matrix renormalisation group calculations.

Source · arXiv v4, pp. 5–6, Fig. 3

### [From tensor-network quantum states to tensorial recurrent neural networks](<https://arxiv.org/pdf/2206.12363v2>)

Dian Wu, Riccardo Rossi, Filippo Vicentini, Giuseppe Carleo · 2023

What does a recurrent network remember in tensor network terms? The authors show how a recurrent network can represent a one-dimensional matrix product state exactly. They extend the memory update to two dimensions and report comparable energy accuracy at much smaller bond dimensions for a square-lattice antiferromagnet.

Source · arXiv v2, Fig. 1 and Sections VI–VII

### [Data-Enhanced Variational Monte Carlo Simulations for Rydberg Atom Arrays](<https://arxiv.org/pdf/2203.04988v2>)

Stefanie Czischek, M. Schuyler Moss, Matthew Radzihovsky, Ejaaz Merali, Roger G. Melko · 2022

Can a small set of measurements speed up the search for a ground state? On a 16 × 16 Rydberg atom array, training on 1,000 simulated measurements alone led to overfitting. Using them for pretraining before minimising the energy substantially reduced the iterations needed to reach a target accuracy.

Source · arXiv v2, Section IV, Fig. 3

## Frustration and optimisation

### [Two-dimensional frustrated J1-J2 model studied with neural network quantum states](<https://arxiv.org/pdf/1903.06713v1>)

Kenny Choo, Titus Neupert, Giuseppe Carleo · 2019

When competing interactions favour incompatible spin patterns, where does a neural network struggle most? The authors compared a convolutional network with exact results on a 6 × 6 square lattice. Among the couplings tested, the largest relative ground-state energy error occurred at J₂/J₁ = 0.55.

Source · arXiv v1, pp. 4–5, Fig. 2(a)

### [Generalization properties of neural network approximations to frustrated magnet ground states](<https://arxiv.org/pdf/1907.08186v3>)

Tom Westerhout, Nikita Astrakhantsev, Konstantin S. Tikhonov, Mikhail I. Katsnelson, Andrey A. Bagrov · 2020

Can a network infer unseen wave function coefficients from a small known subset? On a strongly frustrated kagome lattice, the network struggled to predict signs even when given the exact magnitudes. With the signs supplied, it predicted the magnitudes much more accurately.

Source · arXiv v3, pp. 5–6, Fig. 5

### [Learning the ground state of a non-stoquastic quantum Hamiltonian in a rugged neural network landscape](<https://arxiv.org/pdf/2011.11214v3>)

Marin Bukov, Markus Schmitt, Maxime Dupont · 2021

Does sampling noise explain why training stalls at high energy? On a frustrated 6 × 6 square lattice, the authors summed over every configuration in the target symmetry sector. Removing sampling noise barely changed the lowest energy reached, pointing to another source of error in this example.

Source · arXiv v3, Section 5.2, Figs. 9–10
