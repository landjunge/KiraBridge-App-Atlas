#!/usr/bin/perl
use strict;
use warnings;
use Digest::SHA qw(sha256_hex);
use Fcntl qw(O_RDONLY O_NOFOLLOW O_NONBLOCK);
use File::Spec;
use File::Temp qw(tempdir);
use FindBin qw($Bin);
use Cwd qw(abs_path);

my $sha = '919d05902537b64f3a948555b1848cf92dcf40e7fdc5ff4ee52041292197ea49';
my $app = '/Applications/beaTunes5.app/Contents';
my $java = "$app/PlugIns/Java/Contents/Home/bin/java";
my $jar = "$app/Java/jaudiotagger-2.2.6-SNAPSHOT.jar";
@ARGV == 2 && $ARGV[0] eq 'header' && $ARGV[1] =~ /\.wav\z/ && -f $ARGV[1] &&
    -s _ <= 67108864 or die "Expected a WAV file up to 64 MiB\n";
my $source = abs_path($ARGV[1]) or die;
sub compile_reader {
    exec {'/usr/bin/python3'} '/usr/bin/python3', '-I', "$Bin/report.py", @ARGV
        or die "Cannot start beaTunes compiler\n";
}
my $cache = File::Spec->tmpdir() . "/atlas-beatunes-$sha";
sysopen(my $in, $cache, O_RDONLY | O_NOFOLLOW | O_NONBLOCK) or compile_reader();
-f $in && -o _ && -s _ <= 65536 or compile_reader();
my $data;
sysread($in, $data, 65537) && sha256_hex($data) eq $sha or compile_reader();
close $in;
my $dir = tempdir(TMPDIR => 1, CLEANUP => 1);
open my $out, '>', "$dir/WaveInfo.class" or die;
print {$out} $data or die;
close $out or die;
my $pid = fork();
defined $pid or die;
if (!$pid) {
    %ENV = (HOME => $dir, TMPDIR => $dir, PATH => '/usr/bin:/bin');
    chdir $dir or die;
    alarm 10;
    exec {$java} $java, '-XX:TieredStopAtLevel=1', '-Djava.awt.headless=true',
        '-cp', "$jar:$dir", 'WaveInfo', $source or die;
}
waitpid($pid, 0) == $pid && $? == 0 or die "Could not read WAV with beaTunes\n";
