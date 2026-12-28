#!/usr/bin/perl
use strict;
use warnings;
use Time::HiRes qw(clock_gettime CLOCK_MONOTONIC);
use File::Temp qw(tempdir);

my %options = (version => '--long-version', nyquist => '--plugin-registration-self-test');
@ARGV == 1 && exists $options{$ARGV[0]} or die "Unsupported diagnostic\n";
my $mode = shift;
my $app = '/Applications/Audacity 4.app/Contents/MacOS/audacity';
my $home = tempdir(CLEANUP => 1);
my $pid = fork();
defined $pid or die "Cannot start diagnostic\n";
if (!$pid) {
    %ENV = (HOME => $home, XDG_CONFIG_HOME => $home, XDG_DATA_HOME => $home, PATH => '/usr/bin:/bin');
    chdir $home or die "Cannot enter temporary folder\n";
    open STDIN, '<', '/dev/null' or die;
    open STDOUT, '>', 'stdout' or die;
    open STDERR, '>', 'stderr' or die;
    exec {$app} $app, $options{$mode} or die;
}
my $deadline = clock_gettime(CLOCK_MONOTONIC) + 12;
my $done;
while (($done = waitpid($pid, 1)) == 0) {
    if (clock_gettime(CLOCK_MONOTONIC) >= $deadline) {
        kill 'KILL', $pid;
        waitpid $pid, 0;
        die "Diagnostic timed out\n";
    }
    select undef, undef, undef, 0.01;
}
my $status = $?;
$done == $pid && $status == 0 or die "Audacity diagnostic failed\n";
my $stream = $mode eq 'version' ? 'stdout' : 'stderr';
open my $file, '<', "$home/$stream" or die;
local $/;
my $text = <$file>;
if ($mode eq 'version') {
    $text =~ /^Audacity4 / && $text =~ /Build:/ or die "Missing version\n";
    $text =~ s/\s+$//;
    print "$text\n";
} else {
    $text =~ /SUCCESS: Found nyquist\.lsp at / or die "Missing Nyquist result\n";
    print "Nyquist initialization passed\n";
}
