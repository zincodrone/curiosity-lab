"""CC0. Symbolic check of the derivative comparison in the exchange proof.
Not a rerun of numerical endpoint reach tables. Requires sympy.
"""
import sympy as s
u,eta=s.symbols('u eta',positive=True)
v=1-u;den=1+eta*u*v
# B= h*v/den; h'/h=eta*u; du/dA=-u.
Bprime_over_h=eta*u*v/den-u*s.diff(v/den,u)
margin=s.factor(1-Bprime_over_h)
expected=v*(1+eta*u*u)/den**2
assert s.simplify(margin-expected)==0
print('Hprime - Bprime = h *',margin)
print('Nonnegative for 0<u<1, eta>=0; H(0)=B(0)=0.')
