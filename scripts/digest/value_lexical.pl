#!/usr/bin/perl
# The value fingerprint of harness.rdfcompare.digest: every N-Quads line read on the
# standard input, its numeric and boolean XSD literals whose lexical form is valid for
# their datatype respelled canonically, the same rules as
# harness.rdfcompare.canonical_value (a form the datatype refuses is left as it is).
# Only the spelling within one process matters: both sides of a comparison go through it.
use strict;
use warnings;
my $X = 'http://www.w3.org/2001/XMLSchema#';
my %bounds = (integer => [undef, undef], nonNegativeInteger => [0, undef],
  positiveInteger => [1, undef], nonPositiveInteger => [undef, 0], negativeInteger => [undef, -1],
  long => ['-9223372036854775808', '9223372036854775807'], int => [-2147483648, 2147483647],
  short => [-32768, 32767], byte => [-128, 127], unsignedLong => [0, '18446744073709551615'],
  unsignedInt => [0, 4294967295], unsignedShort => [0, 65535], unsignedByte => [0, 255]);
sub intcanon {    # a canonical decimal integer string, or undef
  my ($v) = @_;
  return undef unless $v =~ /^([+-]?)0*([0-9]+)$/;
  my ($s, $d) = ($1, $2);
  return $d eq '0' ? '0' : ($s eq '-' ? "-$d" : $d);
}
sub cmpint {    # compare two canonical integer strings
  my ($a, $b) = @_;
  my ($na, $nb) = (($a =~ /^-/) ? 1 : 0, ($b =~ /^-/) ? 1 : 0);
  return $na ? -1 : 1 if $na != $nb;
  my ($aa, $bb) = map { (my $t = $_) =~ s/^-//; $t } ($a, $b);
  my $c = length($aa) <=> length($bb) || $aa cmp $bb;
  return $na ? -$c : $c;
}
sub canon {
  my ($v, $t) = @_;
  if ($t eq 'boolean') {
    return 'true' if $v eq 'true' || $v eq '1';
    return 'false' if $v eq 'false' || $v eq '0';
    return undef;
  }
  if (exists $bounds{$t}) {
    my $c = intcanon($v);
    return undef unless defined $c;
    my ($lo, $hi) = @{$bounds{$t}};
    return undef if defined $lo && cmpint($c, intcanon("$lo")) < 0;
    return undef if defined $hi && cmpint($c, intcanon("$hi")) > 0;
    return $c;
  }
  if ($t eq 'decimal') {
    return undef unless $v =~ /^([+-]?)([0-9]*)(?:\.([0-9]*))?$/ && ($2 ne '' || (defined $3 && $3 ne ''));
    my ($s, $i, $f) = ($1, $2, defined $3 ? $3 : '');
    $i =~ s/^0+//; $f =~ s/0+$//;
    $i = '0' if $i eq '';
    my $r = $f eq '' ? $i : "$i.$f";
    return '0' if $r eq '0';
    return $s eq '-' ? "-$r" : $r;
  }
  if ($t eq 'double' || $t eq 'float') {
    return 'INF' if $v eq 'INF' || $v eq '+INF';
    return $v if $v eq '-INF' || $v eq 'NaN';
    return undef unless $v =~ /^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$/;
    my $x = $v + 0;
    $x = unpack('f', pack('f', $x)) if $t eq 'float';
    return sprintf($t eq 'float' ? '%.9g' : '%.17g', $x);
  }
  return undef;
}
my $types = join '|', 'boolean', 'decimal', 'double', 'float', keys %bounds;
while (my $line = <STDIN>) {
  $line =~ s{"((?:[^"\\]|\\.)*)"\^\^<\Q$X\E($types)>}{
    my ($v, $t) = ($1, $2); my $c = canon($v, $t);
    defined $c ? "\"$c\"^^<$X$t>" : "\"$v\"^^<$X$t>" }ge;
  print $line;
}
