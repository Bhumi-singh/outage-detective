# Fix guides (DRAFT - please review before these are used)

## machine down
1. In the ResourceManager and NameNode web pages, find the node that stopped reporting.
2. Check that the machine is powered on and reachable (ping, SSH). Read its system log.
3. Restart the machine, or its NodeManager and DataNode services.
4. If it cannot recover, decommission it and let HDFS re-replicate its blocks. Re-run failed jobs.

## network disconnection
1. From the affected node, ping the NameNode and ResourceManager and test their ports.
2. Check the cable, network interface, switch port, DNS / hosts file and firewall rules.
3. Restore the connection, then confirm the node shows as live again.
4. Re-run the job if it failed.

## disk full
1. On each node, check free space (Linux: df -h, Windows: check the drive) for Hadoop local and data folders.
2. Delete old logs and temporary files. Do not delete HDFS block folders by hand.
3. Add disk space or point yarn.nodemanager.local-dirs at a larger disk, then restart the NodeManager.
4. Re-run the job.
